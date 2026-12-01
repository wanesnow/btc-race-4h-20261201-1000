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
- During the initial activity budget, alternate an 11% position adjustment every six observed bars, with its target floored at 110 USDC. After 22 filled orders, stop this paced adjustment and trade only changes in the core signal.
- Reserve one activity clip within the liquidity cap during that budget, so a capped core cannot block the paced adjustment.
- Submit buys only when their notional reaches the protocol's minimum of 100 USDC; sell the full position when returning to cash.
- Cap total position value at 0.2% of the latest effective pool depth. Permanently disable the core position after a 15% equity drawdown; only the bounded activity budget remains.

There is no wall-clock access, environment-dependent behavior, network access, filesystem input, randomness, external dependency, or embedded market data. The program keeps only a bounded rolling history in memory. Decisions use closed bars and the account reported by the harness, never future prices.

## Validation

The inherited bot lost **11.730948 USDC** on this competition's frozen dev day. Development compares independently implemented momentum, mean-reversion and breakout parameter families with a local next-open replay whose integer fills reproduce that starting official local grade exactly.

The early momentum entry returns **+26.605726 USDC** in both the kit's two-execution local grade and the server's dev grade. A subsequent lower-cost activity refinement returns **+26.678937 USDC** in the research replay, with 23 fills, minimum buy **110 USDC**, zero rejections and maximum drawdown **0.6503531%**. The final committed implementation is verified with the kit's two-execution `grade-local` command before submission. The process driver's runtime differs from the server's pinned container, so its result digest is not presented as the server's digest.

This is one published development day, not evidence of future profitability. Cold-start tests of its six four-hour slices make 22 or 23 trades each, but four slices lose money after costs; their PnLs are -1.946148, +0.698636, -1.581698, -5.961517, +3.936063 and -1.169331 USDC. All 21 overlapping four-hour development windows, started hourly, also make at least 22 trades; only eight are profitable, with mean PnL -0.200283 USDC. These windows are development data used during selection, not an unseen test set. Fees, slippage and impact matter, especially in a flat market. The strategy and protocol implementation are our own work; no baseline or SDK source is copied into this repository.

Additional synthetic checks cover constant prices, a declining-equity minimum-notional floor, activity capacity within a shallow liquidity cap, the defensive drawdown latch, trailing-stop cooldown and missing-bar handling. Constant prices produce a loss after costs; activity compliance does not imply profitability.

```sh
node /path/to/kit/cli/makefun.mjs grade-local --kit /path/to/kit --bot "$PWD" --driver process
```

Only paper money is traded. Race returns and prizes are not guaranteed.

Entries close **December 2, 2026 at 10:00 UTC**. Only the subsequent 10:15–14:15 UTC race determines ranking and prizes; development PnL is only an eligibility gate.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>
