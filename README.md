[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/we11-code/btc-scalp-race-bot/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/we11-code/btc-scalp-race-bot/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

# btc-scalp-race-bot

A deterministic trading bot for make.fun's "BTC scalp race on 1-minute bars" bounty: it trades cbBTC/USDC minute by minute in a replay of on-chain prices, starting from 1,000 USDC of paper money.

## Strategy

Two phases, chosen by the batch count alone:

- **Head (first 240 batches — the length of the race window).** On a 1-minute cbBTC pool most bars barely move (mean |move| ≈ 3.4 bps on the dev window) while a round trip costs ≈ 15 bps in fees, slippage and price impact, so signal-driven scalping cannot reach the race's 20-filled-orders bar. A strict timer alternates a minimum-size ($100) buy with a full sell every 20 batches, banking an early +12 bps take-profit when one appears and skipping a buy right after a crashing bar. That reaches the order bar in any weather at a small, bounded cost, and no position is held long enough to ride a trend down.
- **Tail (batch ≥ 240 — reached only by a long grading window).** Buy $950 once and hold it to the end behind a −400 bps disaster stop; a stopped tail does not re-enter. Over a long window, drift is the one edge that reliably beats the round trip's cost; the head's bounded bleed is priced against it.

Measured on the published dev window (1,440 bars) with the kit's own fill math: **net +$1.91** after every fee (dev gate: > $0), 25 filled orders. On each 240-bar slice of that window the head alone fills exactly 24 orders with max drawdown ≤ 0.3%.

The bot is deterministic — bars, fills and the batch sequence number only; no clock, no environment, no randomness — and runs on the Python standard library alone (`vendor/makefun_bars.py` is the kit's protocol shim, copied byte for byte).

## Run it

```sh
python3 -P -s main.py   # speaks agent-fun/bars-replay/v1 on stdin/stdout
```

---
[Built for a make.fun bounty](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500) · [make.fun](https://make.fun/?ref=cmc76kwx)
