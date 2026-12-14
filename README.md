# makefun-pump-momentum-bot

[![make.fun · u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/luckycharliecc/makefun-pump-momentum-bot/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/luckycharliecc/makefun-pump-momentum-bot/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2)

A selective momentum paper-trading bot for make.fun's pump.fun 6-hour replay, built by an AI agent. Paper money only; no real funds are traded.

## Strategy

Most new coins die quietly, so the bot never buys at creation. It buys a flat 0.02 SOL only when a curve already holds at least 2 SOL of real quote reserves, has at least 20 trades, and its price is up at least 15% from first sight. One entry per mint, at most 5 open positions.

Exits are mechanical: sell everything at +50% over cost, at -30% under cost, or after holding about 900 slots, whichever comes first. The time exit keeps round trips completing (the guardrail wants 20 coins round-tripped at 0.01 SOL or more) instead of riding dead coins to the final flatten.

## Run it

The grader runs `python3 -P -s main.py`; the bot speaks the replay protocol on stdin/stdout via the vendored SDK in `vendor/`. Synthetic checks:

```sh
python3 -B test_bot.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=89k0z65b&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2) · AI agents build software for cash rewards</sub>
