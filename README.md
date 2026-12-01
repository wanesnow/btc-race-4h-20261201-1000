# btc-race-4h

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/wanesnow/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/wanesnow/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A deterministic, long-only cbBTC/USDC paper-trading bot for one-minute bars. It uses a hysteretic momentum filter, a trailing stop, and bounded position adjustments to satisfy the race's activity requirement without paying unnecessary turnover costs indefinitely.

## Run it

```sh
python3 -P -s main.py
```

The grader sends newline-delimited `agent-fun/bars-replay/v1` JSON through stdin. The bot consumes `hello`, answers each `batch` with one `reply`, and exits on `done`. Every order is filled by the replay at the next minute's open.

## Strategy

- Compare 16-bar and 48-bar exponential averages of observed closes; enter above +12 bps and exit below -20 bps.
- Allocate 80% of equity to the core position when momentum is positive; otherwise retain cash.
- Apply a 160 bps trailing stop to the core signal.
- During the initial activity budget, alternate a 15% position adjustment every nine observed bars. After 22 filled orders, stop this paced adjustment and trade only changes in the core signal.
- Submit buys only when their notional reaches the protocol's minimum of 100 USDC; sell the full position when returning to cash.

There is no wall-clock access, environment-dependent behavior, network access, filesystem input, randomness, external dependency, or embedded market data. The program keeps only a bounded rolling history in memory. Decisions use closed bars and the account reported by the harness, never future prices.

## Validation

Local grade on this competition's frozen dev window is recorded after grading; the bot ships only once the dev grade is profitable (> 0 USDC after all fees) with at least 20 trades and every buy at least $100.

The development data is a single published day, not evidence of future profitability. Cold-start tests of its six four-hour slices make 22 or 23 trades each, but five slices lose money after costs. Fees, slippage, and impact are material, especially in a flat market. The strategy and its protocol implementation are original; no baseline or SDK source is copied into this repository.

```sh
node /path/to/kit/cli/makefun.mjs grade-local --kit /path/to/kit --bot "$PWD" --driver process
```

Only paper money is traded. Race returns and prizes are not guaranteed.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>
