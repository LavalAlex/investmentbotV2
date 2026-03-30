# ETH Baseline — 000

**Date**: 2026-03-25
**Symbol**: ETH/USDT
**Timeframe**: 15m + 1h
**Backtest window**: 180 days (2025-09-27 → 2026-03-26)
**System**: BTC-derived (no ETH tuning)

---

## Parameters

| Parameter | Value |
|---|---|
| Stop loss | 0.6% |
| Take profit (LONG) | 1.2% |
| Take profit (SHORT) | 2.2% |
| Break-even trigger | +0.8% |
| Fee (round-trip) | 0.2% |
| Circuit breaker | 2 consecutive losses → 48h pause |
| Regime filter (LONG) | Price > 1h EMA200 required |
| Signal engine | BTC baseline (score ≥ 4, hard + soft filters) |

---

## Results

| Metric | Value |
|---|---|
| Total trades | 124 |
| Wins / Losses | 22 / 102 |
| Win rate | 17.74% |
| Cumulative return | **-27.82%** |
| Avg return / trade | -0.2587% |
| Best trade | +2.0000% |
| Worst trade | -1.4475% |
| Max drawdown | **29.30%** |
| Profit factor | **0.5050** |
| Expectancy | -0.2587% / trade |
| Avg trade duration | 111.3 min |
| Longest win streak | 2 |
| Longest loss streak | **21** |

---

## LONG vs SHORT Breakdown

| Side | Trades | Wins | Losses | Win rate | Cumul. return | PF |
|---|---|---|---|---|---|---|
| LONG | 60 | 12 | 48 | 20.00% | -16.37% | 0.4184 |
| SHORT | 64 | 10 | 54 | 15.62% | -13.69% | 0.5817 |

---

## Monthly Returns

| Month | Trades | Wins | Losses | Return |
|---|---|---|---|---|
| 2025-09 | 3 | 0 | 3 | -2.38% |
| 2025-10 | 21 | 6 | 15 | +0.21% |
| 2025-11 | 20 | 4 | 16 | -2.13% |
| 2025-12 | 22 | 5 | 17 | -4.05% |
| 2026-01 | 25 | 5 | 20 | -7.07% |
| 2026-02 | 13 | 1 | 12 | -5.11% |
| 2026-03 | 20 | 1 | 19 | -10.90% |

---

## Signal Activity

| Event | Count |
|---|---|
| BUY signals generated | 138 |
| SELL signals generated | 123 |
| CB activations | **47** |
| CB-blocked entries | **384** |
| Regime-blocked LONGs | 7 |

---

## Break-Even Mechanism Analysis

| Category | Count |
|---|---|
| BE triggered → TAKE PROFIT | 20 |
| BE triggered → SL (whipsaw at entry) | 34 |
| No BE → TAKE PROFIT | 2 |
| No BE → SL (full loss) | 68 |

---

## Exit Reason Summary

| Exit reason | LONG | SHORT |
|---|---|---|
| STOP_LOSS | 48 | 54 |
| TAKE_PROFIT | 12 | 10 |

---

## ETH Market Context (Sep 2025 – Mar 2026)

ETH began the period near **$4,500** and declined to approximately **$1,769** (minimum), a drawdown of ~60% over the 180-day window. The market structure was:

- Sep–Oct 2025: volatile ranging at $3,700–$4,750, brief upside to $4,750 then sharp drop
- Nov–Dec 2025: downtrend from $4,000 to $2,700
- Jan 2026: acceleration of decline from $3,300 to $2,700
- Feb 2026: crash to $1,769, brief recovery to $2,100
- Mar 2026: whipsaw range $1,900–$2,350

---

## Failure Analysis

### 1. Win rate catastrophically below break-even

Break-even win rates:
- LONG: SL=0.6%, TP=1.2% → break-even = **33.3%** needed — actual: 20.0%
- SHORT: SL=0.6%, TP=2.2% → break-even = **~23%** needed (accounting for BE stops) — actual: 15.62%

Both sides are far below break-even. The system is **anti-correlated with ETH direction** — it fires BUY at local tops and SELL at local bottoms.

### 2. Circuit breaker chronically hyperactive

47 CB activations in 180 days = fires every **3.8 days on average**. The CB blocked 384 entry attempts — more than 3× the trades actually executed (124). The system spent a large fraction of the 180 days locked out.

This reveals a cascading failure: consecutive losses → CB pause → market moves while blocked → re-entry at a worse level → more losses → another CB.

### 3. LONG entries during declining EMA200

The regime filter (price > 1h EMA200) only blocked 7 LONGs. But analysis of the 1h data shows the 1h EMA200 was **declining** through most of the 180-day window. When ETH's EMA200 is declining, it means the macro trend is bearish. LONG entries taken when price briefly bounces above a declining EMA200 are failed bounces — the primary downtrend resumes and the trade hits stop loss.

Specific examples of "price above declining EMA200 → LONG taken → lost":
- Oct 5–6: ETH at $4,500–4,700, EMA200 ~$4,460 (rising briefly) → 5 LONGs taken
- Feb 25 – Mar 25: EMA200 at $1,945–$2,146 (declining or flat) → 15 LONGs, only 1 win

### 4. SHORT win rate below random

For a purely random entry with 0.6% SL and 2.2% TP, expected win rate ≈ 21%. The actual SHORT win rate of 15.62% is below random, meaning even the directional signal for SHORT is not providing edge. SHORT signals fire during temporary ETH bounces (when bearish filters align briefly), but the bounce continues for another candle, hitting the SL before the trend resumes.

### 5. Confidence distribution shows no useful filtering exists

92% of entry signals (240/261) were already HIGH confidence. Restricting to HIGH confidence would not improve signal quality — the issue is that "high confidence on ETH 15m" does not translate to edge.

---

## BTC Baseline Comparison

| Metric | BTC (baseline) | ETH (baseline) |
|---|---|---|
| Profit factor | ~1.27 | 0.5050 |
| Cumulative return | ~+15% | -27.82% |
| Max drawdown | ~8% | 29.30% |
| Win rate | ~40% | 17.74% |
| CB events | moderate | 47 |

The BTC-derived system fails completely on ETH. The core assumptions of the BTC signal engine (trend persistence at 15m, EMA-based momentum continuation) do not hold for ETH's behavior in this market environment.

---

## Status

**FAILED — does not meet ETH acceptance criteria**

Required: PF ≥ 1.15, positive return, controlled drawdown
Achieved: PF 0.51, -27.82% return, 29.3% drawdown

Proceed to Experiment 001.
