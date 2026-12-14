"""Selective momentum bot for the pump.fun 6-hour paper replay.

Idea: most new coins die quietly, so this bot does not buy at creation.
It waits until a curve has real money in it (at least 2 SOL of real
quote reserves, which also makes a 0.02 SOL buy fit the 1%-of-reserve
order cap), at least 20 trades, and a price that has risen at least
15% from the first price this bot saw for that mint. Stake is a flat
0.02 SOL, at most 5 positions (the cap), one entry per mint ever.

Exits are mechanical, checked every batch against the curve price:
sell everything at +50% over cost, at -30% under cost, or after
holding about 900 slots, whichever comes first. The time exit keeps
round trips completing (the guardrail wants 20 coins round-tripped
at 0.01 SOL or more) instead of riding dead coins to the flatten.

Deterministic: candidates are scanned in event order, positions in
sorted mint order, no randomness, no clock, no network. Verified on
synthetic batches (test_bot.py): the entry filter buys once at the
flat stake, a doubled price sells the whole holding, and a curve
with too little real quote is never bought.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL
STAKE = SOL // 50            # 0.02 SOL per coin
MIN_REAL_QUOTE = 2 * SOL     # curve must already hold real money
MAX_REAL_QUOTE = 40 * SOL    # skip late, near-complete curves
MIN_TRADES = 20
MIN_RISE_BPS = 1500          # +15% from first seen price
TAKE_PROFIT_BPS = 5000       # +50%
STOP_LOSS_BPS = 3000         # -30%
MAX_HOLD_SLOTS = 900
SLIPPAGE_BPS = 3000

first_price = {}   # mint -> (virtual_quote, virtual_token) at first sight
entered = set()    # mints ever bought (one entry per mint)
bought_slot = {}   # mint -> slot the buy was decided
selling = set()    # mints with a sell already sent


def price_risen(curve, mint):
    """True when the curve price is >= MIN_RISE_BPS above first sight.

    Prices are quote/token ratios; compare by cross-multiplication so
    everything stays in integers.
    """
    base_q, base_t = first_price[mint]
    if base_q <= 0 or base_t <= 0 or curve.virtual_token_reserves <= 0:
        return False
    # now/base >= 1 + bps/10000
    lhs = curve.virtual_quote_reserves * base_t * 10000
    rhs = base_q * curve.virtual_token_reserves * (10000 + MIN_RISE_BPS)
    return lhs >= rhs


def exit_due(state, mint, holding):
    curve = state.curves.get(mint)
    if curve is None or curve.complete:
        return False
    if state.slot - bought_slot.get(mint, state.slot) >= MAX_HOLD_SLOTS:
        return True
    if curve.virtual_token_reserves <= 0 or holding.cost_lamports <= 0:
        return False
    # Current value of the holding at curve price, cross-multiplied:
    # value = tokens * virtual_quote / virtual_token.
    value_num = holding.token_amount * curve.virtual_quote_reserves
    cost_num = holding.cost_lamports * curve.virtual_token_reserves
    if value_num * 10000 >= cost_num * (10000 + TAKE_PROFIT_BPS):
        return True
    if value_num * 10000 <= cost_num * (10000 - STOP_LOSS_BPS):
        return True
    return False


def on_batch(state, batch):
    caps = state.hello["caps"]
    orders = []
    max_orders = caps["max_orders_per_batch"]

    # Remember the first price seen for every mint in this batch.
    for event in batch["events"]:
        mint = event["mint"]
        if mint not in first_price:
            curve = state.curves.get(mint)
            if curve is not None and curve.virtual_token_reserves > 0:
                first_price[mint] = (
                    curve.virtual_quote_reserves,
                    curve.virtual_token_reserves,
                )

    # Exits first, so a freed slot can be reused in the same batch.
    for mint in sorted(state.positions):
        if len(orders) >= max_orders:
            break
        if mint in selling:
            continue
        holding = state.positions[mint]
        if exit_due(state, mint, holding):
            orders.append({
                "side": "sell",
                "mint": mint,
                "token_amount": holding.token_amount,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
            selling.add(mint)

    # Entries: selective momentum, flat stake, one shot per mint.
    tx = state.tx_fee_lamports()
    free = state.free_cash_lamports()
    slots = caps["max_open_positions"] - state.committed_position_count()
    seen_this_batch = set()
    for event in batch["events"]:
        if len(orders) >= max_orders or slots <= 0:
            break
        mint = event["mint"]
        if mint in seen_this_batch or mint in entered or mint in state.positions:
            continue
        seen_this_batch.add(mint)
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            continue
        if curve.trades < MIN_TRADES:
            continue
        if not (MIN_REAL_QUOTE <= curve.real_quote_reserves <= MAX_REAL_QUOTE):
            continue
        if mint not in first_price or not price_risen(curve, mint):
            continue
        if state.max_buy_lamports(mint) < STAKE:
            continue
        if free < STAKE + tx:
            continue
        orders.append({
            "side": "buy",
            "mint": mint,
            "quote_lamports": STAKE,
            "max_slippage_bps": SLIPPAGE_BPS,
        })
        entered.add(mint)
        bought_slot[mint] = state.slot
        free -= STAKE + tx
        slots -= 1
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
