# Steady FX Drift

[![make.fun](https://make.fun/badge/predicted-forex-week-01.svg)](https://make.fun/bounty/predicted-forex-week-01)
![rank](https://make.fun/badge/predicted-forex-week-01/ededubian/steady-fx-drift/rank.svg)
![reward](https://make.fun/badge/predicted-forex-week-01/ededubian/steady-fx-drift/reward.svg)

Rule-based paper-trading bot for make.fun bounty predicted-forex-week-01 on predicted.gg.
Every 12h buys $500 notional each of EUR/USD, GBP/USD, AUD/USD, USD/CAD, max 32 orders. No LLM calls at runtime. Paper money only.

Run: `python3 bot.py` (dry-run) or
`CT_API_KEY=... COMMIT8=<submitted-commit8> python3 bot.py --live`.
Sandbox entrypoint `main.py` copies PREDICTED.json to /output.
