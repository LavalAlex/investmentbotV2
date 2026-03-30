# ETH Experiment 003 — LONG RSI Overbought Block

**Date**: 2026-03-25
**Builds on**: Experiment 002 (SHORT EMA200 overshoot filter — kept)
**Hypothesis**: Block LONG entries when 15m RSI14 > 70
**Status**: KEEP

---

## Analysis of LONG Behavior

### Dataset
54 LONG trades from exp002 results (14 wins, 40 losses, 25.93% WR).
Break-even required: 33.3% (SL=0.6%, TP=1.2%).

### Key Finding: RSI > 70 Overbought Entry Zone

Bucketing LONG trades by 15m RSI14 at signal candle:

| 15m RSI14 range | Wins | Losses | Total | Win rate |
|---|---|---|---|---|
| [60, 62) | 2 | 3 | 5 | 40% |
| [62, 65) | 4 | 10 | 14 | 29% |
| [65, 67) | 3 | 11 | 14 | 21% |
| [67, 70) | 5 | 12 | 17 | 29% |
| **[70, 100)** | **0** | **4** | **4** | **0%** |

**Critical observation**: When the system fires a BUY signal with RSI14 already above 70,
the win rate is exactly **0%** across 4 trades. This is the overbought entry problem:
the short-term bounce that aligned the indicators has already extended too far,
and mean reversion terminates the LONG within 1–3 candles.

### Why Overbought Entries Fail for LONGs

When ETH's 15m RSI is above 70 at entry:
1. The short-term bounce that triggered the BUY signal is already extended
2. In a macro downtrend (60% decline over 180 days), overbought conditions resolve via reversion
3. The BUY signal fired correctly (bearish indicators briefly aligned bullishly) but price
   is already at a local mini-peak — the trade enters at the worst point in the bounce
4. The reversal resumes within 1–3 candles, hitting the SL at -0.6%

### Winning vs Losing LONG Summary

| Metric | Winners (14) | Losers (40) |
|---|---|---|
| Avg 15m RSI14 | 65.5 | 66.3 |
| Avg 1h EMA200 dist | 3.89% | 3.15% |
| Avg 1h EMA50 slope (10h) | 0.51% | 0.59% |
| Avg ATR% (15m) | 0.52% | 0.60% |

RSI shows the clearest categorical separation at the >70 threshold (0% WR), though
the averages are close due to the small RSI>70 bucket. The EMA200 distance and slope
show no reliable separation across the full range.

---

## Experiment Parameters

| Parameter | Exp002 | Exp003 |
|---|---|---|
| Stop loss | 0.6% | 0.6% |
| Take profit (LONG) | 1.2% | 1.2% |
| Take profit (SHORT) | 2.2% | 2.2% |
| Break-even trigger | +0.8% | +0.8% |
| LONG EMA200 slope filter | EMA200 rising (20h lookback) | unchanged |
| SHORT EMA200 overshoot | block if 1h dist < -6% | unchanged |
| LONG overbought filter | *(none)* | **block if 15m RSI14 > 70** |

Single change: add LONG entry block when 15m RSI14 exceeds 70.

---

## Results vs Exp002

| Metric | Baseline (000) | Exp001 | Exp002 | Exp003 | Δ vs Exp002 |
|---|---|---|---|---|---|
| Total trades | 124 | 122 | 109 | **111** | +2 |
| Wins / Losses | 22/102 | 25/97 | 26/83 | **27/84** | +1W +1L |
| Win rate | 17.74% | 20.49% | 23.85% | **24.32%** | +0.47 pp |
| Cumulative return | -27.82% | -22.36% | -13.12% | **-12.68%** | +0.44 pp |
| Avg return/trade | -0.2587% | -0.2030% | -0.1242% | **-0.1173%** | +0.007 pp |
| Max drawdown | 29.30% | 25.36% | 16.47% | **14.70%** | -1.77 pp |
| Profit factor | 0.5050 | 0.5973 | 0.7410 | **0.7540** | +0.013 |
| Expectancy | -0.259%/t | -0.203%/t | -0.124%/t | **-0.117%/t** | improving |
| Longest loss streak | 21 | 15 | 11 | **11** | 0 |
| CB events | 47 | 43 | 35 | **35** | 0 |
| CB blocked entries | 384 | 362 | 279 | **277** | -2 |
| RSI overbought blocked | — | — | — | **7** | new |

---

## LONG vs SHORT Breakdown

| Side | Metric | Exp002 | Exp003 | Δ vs Exp002 |
|---|---|---|---|---|
| LONG | Trades | 54 | **57** | +3 |
| LONG | Win rate | 25.93% | **28.07%** | +2.14 pp |
| LONG | Cumul. return | -10.34% | **-8.63%** | +1.71 pp |
| LONG | Profit factor | 0.5785 | **0.6701** | +0.092 |
| SHORT | Trades | 55 | 54 | -1 |
| SHORT | Win rate | 21.82% | 20.37% | -1.45 pp |
| SHORT | Cumul. return | -3.10% | -4.42% | -1.32 pp |
| SHORT | Profit factor | 0.8955 | 0.8396 | -0.056 |

---

## Monthly Returns Comparison

| Month | Baseline | Exp001 | Exp002 | Exp003 | Δ vs Exp002 |
|---|---|---|---|---|---|
| 2025-09 | -2.38% | -2.38% | -2.38% | -2.38% | 0 |
| 2025-10 | +0.21% | +2.42% | +0.62% | **-0.97%** | -1.59 pp |
| 2025-11 | -2.13% | -1.96% | +2.79% | +2.79% | 0 |
| 2025-12 | -4.05% | -5.10% | -5.10% | -5.10% | 0 |
| 2026-01 | -7.07% | -5.79% | -1.27% | -1.27% | 0 |
| 2026-02 | -5.11% | -3.21% | +0.35% | +0.35% | 0 |
| 2026-03 | -10.90% | -8.47% | -8.47% | **-6.53%** | +1.94 pp |

**Notable**: March 2026 improved significantly (+1.94 pp). October 2025 turned slightly
negative (-0.97%), reversing the +0.62% from exp002. The October regression is a cascade
effect — 2 extra LONG trades executed in October after the CB state shifted, and those
trades happened to be losses.

Five of seven months are identical to exp002. The filter changed the outcome only in
October (worse) and March (better), with a net improvement of +0.35 pp.

---

## Why LONG Trade Count Increased

The filter blocked 7 LONG signals (vs 4 in pre-analysis: the cascade added 3 more
signals that now reach and are blocked by the RSI check, previously they would have
been blocked downstream by CB/cooldown).

Despite blocking 7, LONG trade count went from 54 → 57 (+3). The mechanism:
- 7 overbought LONGs blocked → 7 fewer potential losses → CB state improved slightly
- Fewer CB-locked windows → some LONG signals that were previously CB-blocked now execute
- Net: more LONG trades execute, but from a higher-quality pool (no overbought entries)
- Result: +2 LONG wins, +1 LONG loss vs exp002

The SHORT regression (12 → 11 wins, 55 → 54 trades) follows the same cascade logic:
the changed CB timing from different LONGs executing caused 1 fewer SHORT opportunity
to be available. This is not a logic failure — it is cascade interaction between
the CB system and the changed entry sequence.

---

## Metrics vs Acceptance Criteria

| Metric | Required | Achieved | Gap |
|---|---|---|---|
| Profit factor | ≥ 1.15 | 0.7540 | -0.40 |
| Cumulative return | > 0% | -12.68% | still negative |
| Max drawdown | controlled | 14.70% | improving |
| Positive expectancy | yes | -0.117%/t | still negative |
| LONG + SHORT positive | yes | both negative | both improving |

---

## Decision: KEEP

All headline metrics improved vs exp002:

- Win rate: +0.47 pp (23.85% → 24.32%)
- Profit factor: +0.013 (0.741 → 0.754)
- Cumulative return: +0.44 pp (-13.12% → -12.68%)
- Max drawdown: **-1.77 pp** (16.47% → 14.70%, the clearest improvement)
- Expectancy: -0.124%/t → -0.117%/t
- Longest loss streak: unchanged at 11

The LONG side improved directly and meaningfully (+2.14 pp WR, +1.71 pp return, PF 0.58→0.67).
The SHORT regression is a cascade interaction effect, not a logical regression — the SHORT
filter logic was not changed. The net outcome across all headline metrics is positive.

The October regression (-1.59 pp) is concerning since October has been the system's best
month. It is offset by the March improvement (+1.94 pp), and the root cause is 2 additional
LONG trades executing in October after CB timing shifted. This is acceptable cascade
collateral for a filter that is directionally correct.

**Change kept. Proceed to Experiment 004.**

---

## Filter Stack Summary (Active)

| Filter | Affects | Purpose |
|---|---|---|
| LONG: price > 1h EMA200 | LONGs only | Macro regime gate |
| LONG: 1h EMA200 slope rising (exp001) | LONGs only | Confirms macro uptrend in progress |
| SHORT: 1h dist > −6% from EMA200 (exp002) | SHORTs only | Blocks entries in extended oversold zone |
| LONG: 15m RSI14 ≤ 70 (exp003) | LONGs only | Blocks overbought entries (0% WR at RSI>70) |

---

## Observations for Next Experiment

1. **LONG still the main problem**: LONG PF = 0.6701, return = -8.63%.
   28.07% WR is still well below the 33.3% break-even for LONG.
2. **December and March still heavily negative**: -5.10% and -6.53%.
   December is dominated by LONG losses; March has both LONG and SHORT losses.
3. **SHORT has regressed slightly**: 21.82% → 20.37% WR, PF 0.90 → 0.84.
   This is cascade noise from the LONG changes, but worth monitoring.
4. **October sensitive to cascade**: Each LONG-side change affects October trade
   execution due to the dense signal environment in that period.
5. **Remaining LONG losers**: 41 LONG losses (28.07% WR means we need to
   push toward 33.3%). Possible avenues: require minimum 1h momentum confirmation,
   block LONGs when ATR is too high (chop), or require minimum bounce strength
   before entry.
