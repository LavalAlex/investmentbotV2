# 🧠 ETH Trading System — Claude Research Protocol

## 🎯 Objective

Develop a **profitable ETH/USDT trading system** inspired by the BTC baseline, but **adapted specifically to Ethereum behavior**.

This is a **research-driven system**, not a blind optimization task.

---

## 🔥 Core Principle

> Do NOT try to make ETH behave like BTC.  
> Discover what works for ETH.

---

## 📊 Reference Benchmark (BTC System)

The BTC system is used as a **quality reference**, not a template.

BTC baseline metrics:
- Profit Factor: ~1.27
- Return: ~+15%
- Max Drawdown: ~8%
- Validated on: 180 days (15m + 1h)

---

## 🎯 ETH Target (Acceptance Criteria)

A valid ETH system should aim for:

- Profit Factor ≥ 1.15 (minimum)
- Preferably PF ≥ 1.20
- Positive cumulative return (180d)
- Controlled drawdown (relative to return)
- Positive expectancy
- Stable performance across both LONG and SHORT

If these cannot be achieved → **state it clearly**.

---

## ⚙️ System Constraints

- Symbol: **ETH/USDT only**
- Timeframe: 15m (with 1h context)
- Backtest window: 180 days
- Deterministic system (no randomness)
- No external AI signals in trading logic
- No live trading (research only)
- All changes must be auditable

---

## 🧪 Research Methodology

### 1. Establish ETH Baseline

Run current BTC-derived system on ETH.

Record:
- Total trades
- Win rate
- Cumulative return
- Max drawdown
- Profit factor
- Expectancy
- Longest loss streak
- LONG metrics
- SHORT metrics

Save as: