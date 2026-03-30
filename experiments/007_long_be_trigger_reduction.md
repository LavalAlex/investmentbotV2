# ETH Experiment 007 — LONG Break-Even Trigger Reduction

**Date**: 2026-03-26
**Builds on**: Experiment 006 (SHORT 1h RSI confirmation — kept)
**Hypothesis**: Lower BE trigger from +0.8% to +0.5% to protect non-BE LONG losses
**Status**: REVERT

---

## Hypothesis

Analysis of exp006 LONG trades showed 23 non-BE losses (avg -0.871%), all hitting SL
without ever reaching the +0.8% BE trigger. The hypothesis: lowering the BE trigger
to +0.5% would protect trades that partially move in our direction before reversing,
converting -0.8% losses into -0.2% BE exits and saving 0.6% per trade.

13 of the 23 non-BE losses lasted >30 min, suggesting they may have had some upward
movement before reversing. The 10 ultra-fast losses (≤30 min) were expected to be
unaffected (they hit SL on the first candle with no upward movement).

---

## Experiment Parameters

| Parameter | Exp006 | Exp007 |
|---|---|---|
| Stop loss | 0.6% | 0.6% |
| Take profit (LONG) | 1.2% | 1.2% |
| Take profit (SHORT) | 2.2% | 2.2% |
| **Break-even trigger** | **+0.8%** | **+0.5%** |
| All exp001-006 filters | unchanged | unchanged |

Single change: reduce BE trigger from +0.8% to +0.5% for both LONG and SHORT.

---

## Results vs Exp006

| Metric | Exp006 (baseline) | Exp007 | Δ |
|---|---|---|---|
| Total trades | 59 | **55** | -4 |
| Wins / Losses | 22/37 | **13/42** | -9W +5L |
| Win rate | 37.29% | **23.64%** | **-13.65 pp** |
| Cumulative return | +3.15% | **-3.77%** | **-6.92 pp** |
| Avg return/trade | +0.058% | **-0.065%** | -0.123 pp |
| Max drawdown | 6.80% | **8.99%** | +2.19 pp |
| Profit factor | 1.1327 | **0.8501** | **-0.283** |
| Expectancy | +0.058%/t | **-0.065%/t** | turned negative |
| Longest loss streak | 8 | **16** | +8 |
| CB events | 14 | **18** | +4 |
| CB blocked entries | 97 | **135** | +38 |

---

## LONG vs SHORT Breakdown

| Side | Metric | Exp006 | Exp007 | Δ |
|---|---|---|---|---|
| LONG | Trades | 45 | **41** | -4 |
| LONG | Win rate | 35.56% | **17.07%** | **-18.49 pp** |
| LONG | Cumul. return | -4.08% | **-11.05%** | **-6.97 pp** |
| LONG | Profit factor | 0.8129 | **0.4165** | **-0.396** |
| SHORT | Trades | 14 | **14** | 0 |
| SHORT | Win rate | 42.86% | **42.86%** | 0 |
| SHORT | Cumul. return | +7.54% | **+8.19%** | +0.65 pp |
| SHORT | Profit factor | 2.6087 | **3.0000** | +0.391 |

SHORT was essentially unchanged. LONG collapsed.

---

## Why the Hypothesis Failed: Reverse Cascade

The failure mechanism is the **reverse cascade** through the CB system:

1. Lowering BE trigger from +0.8% to +0.5% causes more LONG trades to trigger BE
2. If price then reverses back through entry, these exit at BE (0% price move = -0.2% net after fee)
3. A BE exit at -0.2% counts as a **negative return** for the CB loss counter
4. More -0.2% exits → more consecutive loss counts → MORE CB events (14 → 18)
5. More CB events → more blocked entries (97 → 135)
6. The CB now blocks quality LONG and SHORT signals during extended pause windows
7. LONG trades that DO execute are from worse windows with fewer opportunities

The BUY signal count dropped from 103 to 72 (−31). This is almost entirely CB-driven:
CB-blocked entries increased by +38. The 3-candle momentum filter also blocked 8 fewer
signals (52 vs 60) because more signals were already blocked by CB before reaching it.

**Key insight**: The CB system treats all negative returns equally — a -0.2% BE exit
triggers the same consecutive loss counter as a -0.8% SL hit. Lowering the BE trigger
introduces MORE small negative exits, accelerating CB trigger frequency.

This is the opposite of the beneficial cascade seen in exp005 (blocking bad trades →
fewer CB events → more good trades execute). The BE trigger reduction creates a
**loss-amplifying** cascade: more near-neutral exits that count as losses → more CB
events → fewer trades execute → concentrated in bad windows.

---

## Decision: REVERT

All headline metrics deteriorated dramatically:

- Win rate: **-13.65 pp** (37.29% → 23.64%) — catastrophic
- Return: **-6.92 pp** (+3.15% → -3.77%) — turned negative
- Profit factor: **-0.283** (1.133 → 0.850) — fell below 1.0
- Max drawdown: **+2.19 pp** (6.80% → 8.99%) — increased
- Longest loss streak: **+8** (8 → 16) — doubled
- Expectancy turned negative

The hypothesis was directionally wrong for this system. The CB mechanism punishes
trade management changes that increase the frequency of small losses, even when
those small losses individually are less bad than the losses they replace.

**REVERT exp007. Approved baseline remains exp006 (PF 1.1327, return +3.15%).**

---

## Lesson

BE trigger tuning in systems with loss-count CB mechanisms must account for:
1. How BE exits affect the loss counter (they count as losses)
2. Whether the new BE level creates MORE near-neutral exits than it eliminates
3. The cascade multiplier: each new CB event blocks ~7 additional signal windows

In this system, the CB is a dominant second-order effect. Any change that increases
the frequency of "loss" events (regardless of size) triggers a cascade that outweighs
the direct benefit of smaller per-loss amounts.

For future BE tuning: the direction should be to RAISE the BE trigger (reduces BE
losses, fewer CB events) rather than lower it — but raising it risks leaving more
SL-bound trades unprotected.

---

## Approved Baseline (exp006)

| Filter | Affects | Purpose |
|---|---|---|
| LONG: price > 1h EMA200 | LONGs only | Macro regime gate |
| LONG: 1h EMA200 slope rising (exp001) | LONGs only | Confirms macro uptrend |
| SHORT: 1h dist > −6% from EMA200 (exp002) | SHORTs only | Blocks extended oversold |
| LONG: 15m RSI14 ≤ 70 (exp003) | LONGs only | Blocks overbought entries |
| LONG: 3c pre-signal move ≥ 0.5% (exp004) | LONGs only | Requires bounce momentum |
| SHORT: 1h EMA50 slope ≥ −0.5% (exp005) | SHORTs only | Blocks overextended downtrend |
| SHORT: 1h RSI14 < 40 (exp006) | SHORTs only | Requires bearish momentum |

Exp006 metrics: PF 1.1327, return +3.15%, DD 6.80%, WR 37.29%, expectancy +0.058%/t.
