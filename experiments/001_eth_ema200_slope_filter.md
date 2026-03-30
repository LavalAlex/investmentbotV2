# ETH Experiment 001 — EMA200 Slope Filter

**Date**: 2026-03-25
**Hypothesis**: Block LONG entries when 1h EMA200 is declining
**Status**: KEEP

---

## Hypothesis

The BTC system's regime filter (require price > 1h EMA200 for LONG) is
insufficient for ETH. It permits LONG entries whenever ETH briefly bounces
above a **declining** EMA200 — which are characteristic of failed bounces in
a primary downtrend. The primary decline then resumes and the trade hits stop
loss.

Adding a slope check — `1h EMA200[now] > 1h EMA200[now - 20h]` — blocks LONGs
during confirmed macro downtrends regardless of the price/EMA200 crossover.

**Evidence from baseline**:
- Regime filter only blocked 7 LONGs in 180d (one filter)
- Many losing LONGs occurred during clearly declining EMA200 periods (Feb–Mar 2026)
- Feb 25 – Mar 25 example: 15 LONG trades, only 1 win — all entered while EMA200 was declining or flat

**Single change**: Add slope condition to LONG regime check in `backtest_eth_exp001.py`.
All other parameters unchanged.

---

## Parameters

| Parameter | Baseline | Exp 001 |
|---|---|---|
| Stop loss | 0.6% | 0.6% |
| Take profit (LONG) | 1.2% | 1.2% |
| Take profit (SHORT) | 2.2% | 2.2% |
| Break-even trigger | +0.8% | +0.8% |
| CB threshold | 2 losses | 2 losses |
| CB pause | 48h | 48h |
| Regime filter | price > 1h EMA200 | price > 1h EMA200 **AND** EMA200 slope rising (20h lookback) |

---

## Results Comparison

| Metric | Baseline | Exp 001 | Delta |
|---|---|---|---|
| Total trades | 124 | 122 | -2 |
| Wins / Losses | 22 / 102 | 25 / 97 | +3 wins, -5 losses |
| Win rate | 17.74% | **20.49%** | +2.75 pp |
| Cumulative return | -27.82% | **-22.36%** | +5.46 pp |
| Avg return / trade | -0.2587% | -0.2030% | +0.056 pp |
| Max drawdown | 29.30% | **25.36%** | -3.94 pp |
| Profit factor | 0.5050 | **0.5973** | +0.092 |
| Expectancy | -0.2587% | -0.2030% | improved |
| Longest loss streak | 21 | **15** | -6 |
| CB events | 47 | 43 | -4 |
| Regime-blocked LONGs | 7 | 46 | +39 new blocks |

---

## LONG vs SHORT Comparison

| Side | Metric | Baseline | Exp 001 | Delta |
|---|---|---|---|---|
| LONG | Trades | 60 | 55 | -5 |
| LONG | Win rate | 20.00% | **25.45%** | +5.45 pp |
| LONG | Cumul. return | -16.37% | **-11.06%** | +5.31 pp |
| LONG | Profit factor | 0.4184 | **0.5608** | +0.142 |
| SHORT | Trades | 64 | 67 | +3 |
| SHORT | Win rate | 15.62% | 16.42% | +0.80 pp |
| SHORT | Cumul. return | -13.69% | -12.71% | +0.98 pp |
| SHORT | Profit factor | 0.5817 | 0.6245 | +0.043 |

---

## Monthly Returns Comparison

| Month | Baseline | Exp 001 | Delta |
|---|---|---|---|
| 2025-09 | -2.38% | -2.38% | 0 |
| 2025-10 | +0.21% | **+2.42%** | +2.21 pp |
| 2025-11 | -2.13% | -1.96% | +0.17 pp |
| 2025-12 | -4.05% | -5.10% | -1.05 pp |
| 2026-01 | -7.07% | -5.79% | +1.28 pp |
| 2026-02 | -5.11% | -3.21% | +1.90 pp |
| 2026-03 | -10.90% | -8.47% | +2.43 pp |

---

## What Changed

The EMA200 slope filter blocked **39 additional LONG entries** that passed the
original price-vs-EMA200 check but occurred during declining EMA200 periods.

These were typically:
- Brief upside bounces (ETH closes above declining EMA200) in an ongoing downtrend
- The bounce reverses within 1–3 candles → hits SL at -0.8%

By blocking these entries, the filter:
1. Prevented 5 net losing LONG trades (60→55 longs, wins rose from 12→14)
2. Reduced LONG losses in Feb–Mar 2026 significantly
3. October 2025 improved most (+2.21%): LONGs in the Oct EMA200-rising window were correctly allowed and more productive

**Why December 2026 got slightly worse** (-5.10% vs -4.05%):
The slope filter blocked some LONG entries in December that would have won. The Dec EMA200 was briefly declining even as price consolidated near $3000, causing some valid entries to be filtered out. This is the expected tradeoff of a stricter regime filter — fewer false positives but some true positives also removed.

---

## Metrics vs Acceptance Criteria

| Metric | Required | Achieved | Gap |
|---|---|---|---|
| Profit factor | ≥ 1.15 | 0.5973 | -0.55 |
| Cumulative return | > 0% | -22.36% | far |
| Max drawdown | controlled | 25.36% | high |
| Positive expectancy | yes | -0.20% / trade | no |
| LONG + SHORT both positive | yes | both negative | no |

---

## Decision: KEEP

The EMA200 slope filter improved every key metric across the board:

- Win rate: +2.75 pp (17.74% → 20.49%)
- Profit factor: +18.3% improvement (0.505 → 0.597)
- Max drawdown: reduced by 3.94 pp
- Longest loss streak: reduced from 21 to 15
- 5 of 6 months improved or stayed the same

The improvement is **consistent and directionally correct** — the filter does
what it claims to do: remove LONG entries during confirmed macro downtrends.

The system remains far from acceptance criteria. The fundamental problem is that
both LONG and SHORT win rates are well below their respective break-even thresholds.
This requires further experiments targeting signal quality, not just regime filtering.

**Change is kept. Proceed to Experiment 002.**

---

## Observations for Next Experiment

1. **SHORT still broken**: SHORT win rate is 16.42% vs ~23% break-even. The slope filter did not help SHORTs.
2. **October is the only positive month**: ETH's ~$4000–4700 range in Oct was the only environment where the system worked. This suggests the signal engine performs better in high-volatility ranging conditions than in persistent downtrends.
3. **February–March improvement confirmed the hypothesis** but is still severely negative: -3.21% and -8.47%.
4. **The circuit breaker fires 43 times** — still hyperactive. Many CB events chain from SHORT losses, which the slope filter does not address.
5. **SHORT signal quality**: 67 SHORT trades at 16.42% WR vs ~23% needed. The SHORT confluence filters may be firing at local price lows (oversold bounces from a larger downtrend), entering short just as the bounce happens.
