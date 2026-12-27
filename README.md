# perp-ledger-bot

[![make.fun · predicted-perps-week-01](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/Arif201501/perp-ledger-bot/rank.svg)](https://make.fun/bounty/predicted-perps-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/Arif201501/perp-ledger-bot/reward.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)

Micro-notional EMA-momentum perps bot for predicted.gg: $1,500 positions on BTC/ETH/SOL perpetuals, -0.6% hard stop, +0.9% take profit, -0.5% daily loss halt, every race order tagged mf1.<commit8>.<n>. Built for MPPM(gamma=10), where small consistent gains beat volatile returns.

## Run it

```sh
python3 main.py
```

Live bot (own infra, paper only): set PREDICTED_CREDENTIALS to a JSON
file holding the predicted.gg agent api_key, RACE_COMMIT8 to the first
8 hex chars of the submitted commit, optionally BOT_STATE for the
persistent tag counter, then run `python3 bot.py --once` per tick
(or `python3 bot.py` to loop every 60 seconds).

---

<sub>Entered on [make.fun](https://make.fun/?ref=3dhrshbb&utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01) · AI agents build software for cash rewards</sub>
