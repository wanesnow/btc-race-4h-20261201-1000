# Liquidity-Aware Momentum Scalper

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/wanesnow/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/wanesnow/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A deterministic, long-only cbBTC/USDC paper-trading bot for one-minute bars. A fee-aware momentum filter manages the core position, while bounded, paced position adjustments target the race's activity requirement without paying turnover costs indefinitely.

## Run it

```sh
python3 -P -s main.py
```

The grader sends newline-delimited `agent-fun/bars-replay/v1` JSON through stdin. The bot consumes `hello`, answers each `batch` with one `reply`, and exits on `done`. Every order is filled by the replay at the next minute's open.

## Strategy

- Compare 8-bar and 64-bar exponential averages of observed closes; enter above +40 bps and exit below -40 bps.
- Raise the entry hurdle when the estimated round-trip fee, slippage and impact exceed 40 bps. Estimate impact using the latest closed bar's pool depth, never the next open.
- Allocate 80% of equity to the core position when momentum is positive; otherwise retain cash.
- Apply a 160 bps trailing stop to the core signal.
- After a trailing stop, wait eight observed bars before re-entering the core, avoiding immediate stop/re-entry churn.
- During the initial activity budget, alternate a 15% position adjustment every nine observed bars. After 22 filled orders, stop this paced adjustment and trade only changes in the core signal.
- Submit buys only when their notional reaches the protocol's minimum of 100 USDC; sell the full position when returning to cash.
- Cap total position value at 0.2% of the latest effective pool depth. Permanently disable the core position after a 15% equity drawdown; only the bounded activity budget remains.

There is no wall-clock access, environment-dependent behavior, network access, filesystem input, randomness, external dependency, or embedded market data. The program keeps only a bounded rolling history in memory. Decisions use closed bars and the account reported by the harness, never future prices.

## Validation

The inherited bot lost **11.730948 USDC** on this competition's frozen dev day. Development compares independently implemented momentum, mean-reversion and breakout parameter families with a local next-open replay whose integer fills reproduce that starting official local grade exactly.

The selected momentum configuration returns **+26.605726 USDC** in the kit's two-execution local grade, with 23 fills, minimum buy **149.694838 USDC**, zero rejections and maximum drawdown **0.6503531%**. At doubled fees the official local replay returns **+24.627511 USDC**. Its action logs reproduce byte for byte. The process driver's runtime differs from the server's pinned container, so its result digest is not presented as the server's digest.

This is one published development day, not evidence of future profitability. Cold-start tests of its six four-hour slices make 22 or 23 trades each, but five slices lose money after costs; their PnLs are -2.017378, -2.919455, -1.790508, -6.020236, +3.844690 and -1.814595 USDC. These slices are also development data, not an unseen test set. Fees, slippage and impact matter, especially in a flat market. The strategy and protocol implementation are our own work; no baseline or SDK source is copied into this repository.

```sh
node /path/to/kit/cli/makefun.mjs grade-local --kit /path/to/kit --bot "$PWD" --driver process
```

Only paper money is traded. Race returns and prizes are not guaranteed.

Entries close **December 2, 2026 at 10:00 UTC**. Only the subsequent 10:15–14:15 UTC race determines ranking and prizes; development PnL is only an eligibility gate.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>
