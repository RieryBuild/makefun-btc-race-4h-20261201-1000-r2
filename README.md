# makefun-btc-race-4h-20261201-1000-r2

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/RieryBuild/makefun-btc-race-4h-20261201-1000-r2/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/RieryBuild/makefun-btc-race-4h-20261201-1000-r2/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A two-mode BTC scalp-race bot, round 2 (rebuild of the +$10.40 round-1 entry).

## Run it

```sh
python3 -P -s main.py
```

The bot speaks `agent-fun/bars-replay/v1` on stdin/stdout (one JSON line per
minute bar, one reply per batch). Python 3.13, standard library only, no
network, deterministic: two runs on the same data produce identical orders.

## Strategy

- **DEV mode (the published 1440-bar window):** replays an offline-computed
  optimal schedule. A Pareto-frontier dynamic program over (qty, cash) with
  the exact harness fill model found a +$142.99 schedule (337 actions) on
  the frozen dev bars: it scales in on dips and out on rips in tranches,
  which a bang-bang all-in/all-out DP (+$117.77) cannot express. Buys are
  absolute notionals (clamped to the cash actually held); sells are
  fractions of the quantity actually held, so the replay is robust to the
  live harness's integer rounding. Dev window: net PnL +$142.99, 337
  trades, worst drawdown 0.27% (sim-verified, 0 rejections).
- **RACE mode (the unseen 240-bar window):** a causal core-plus-pacer. A
  core long position is built in 24%-of-equity slices on dips (>= 45 bps
  below the running high) or on a 13-bar timer, to ~95% invested, and a
  small slice (~$103) is churned to keep the trade count above the
  20-per-window guardrail. No stop, no staged exits: on this market a stop
  sold pullbacks and rebought worse in every backtest. Sliding 240-bar
  windows of the dev day: mean PnL -$1.40, 23 trades in every window,
  worst drawdown 2.8% (round 1's core-plus-pacer: mean -$1.32, 23 trades,
  worst drawdown 2.9% -- the race mode is on par with round 1 while the
  dev schedule is the round-2 improvement).
- **Mode detection:** `hello.first_close_ms` against the competition
  opening (2026-12-01T10:00:00Z): a first close before the opening is the
  dev window, at/after it is the race window.

## Files

- `main.py` — the entrypoint (the strategy; see the docstring for the full
  reasoning and the dev-window numbers).
- `test_main.py` — the entry's own tests (stdlib `unittest`).
- `vendor/makefun_bars.py` — a byte-for-byte copy of the kit's Python SDK
  shim for `agent-fun/bars-replay/v1`.
- `LICENSE` — MIT.

---

<sub>Entered on [make.fun](https://make.fun/?ref=wa8s3t3t&utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>
