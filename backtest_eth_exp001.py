"""
ETH Backtest — Experiment 001
EMA200 Slope Filter: Block LONG entries when 1h EMA200 is declining.

Hypothesis:
    The BTC system's regime filter (price > 1h EMA200) permits LONG entries
    whenever ETH briefly bounces above a DECLINING EMA200. These are failed
    bounces — the primary downtrend resumes and the trade hits stop loss.
    Adding a slope check (current EMA200 > EMA200 20 periods ago) ensures
    we only take LONGs during confirmed macro uptrends, not during bear
    market relief rallies.

Change from baseline:
    - One new condition added to LONG regime filter in the backtest loop:
      also block LONG if 1h EMA200[t] < 1h EMA200[t-20h]
    - All other parameters identical to baseline.

Usage:
    python3 backtest_eth_exp001.py
"""

import csv
import json
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from config import ENABLE_CLAUDE_FILTER
from indicators import add_indicators
from signal_engine import generate_signal

SYMBOL    = "ETH/USDT"
TIMEFRAME = "15m"

RESULTS_DIR       = "data"
PATH_15M          = f"{RESULTS_DIR}/ETHUSDT_15m_last_180d.csv"
PATH_1H           = f"{RESULTS_DIR}/ETHUSDT_1h_last_200d.csv"
OUTPUT_PATH       = f"{RESULTS_DIR}/backtest_ETHUSDT_180d_exp001.json"
EQUITY_CURVE_PATH = f"{RESULTS_DIR}/equity_curve_ETHUSDT_180d_exp001.csv"

# Identical to baseline
MIN_WARMUP            = 50
STOP_LOSS_PCT         = 0.6
TAKE_PROFIT_PCT       = 1.2
SHORT_TAKE_PROFIT_PCT = 2.2
BREAK_EVEN_TRIGGER_PCT = 0.8
CB_LOSS_THRESHOLD     = 2
CB_PAUSE_HOURS        = 48
FEE_PER_SIDE_PCT      = 0.1
ROUND_TRIP_FEE_PCT    = FEE_PER_SIDE_PCT * 2
REGIME_FILTER_LONG    = True
BLOCK_LONG_LOW_VOL    = False

# -----------------------------------------------------------------------
# EXPERIMENT 001 parameter
# -----------------------------------------------------------------------
# Number of 1h periods to look back when computing EMA200 slope.
# If EMA200[now] < EMA200[now - EMA200_SLOPE_LOOKBACK] → EMA200 is DECLINING
# → LONG entry BLOCKED.
EMA200_SLOPE_LOOKBACK = 20  # 20 hours


def load_dataset(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset not found: {path}")
    df = pd.read_csv(path, parse_dates=["open_time", "close_time"])
    df.set_index("open_time", inplace=True)
    df.index = pd.to_datetime(df.index, utc=True)
    required = ["open", "high", "low", "close", "volume"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset missing required columns: {missing}")
    return df


def run_backtest(df_raw, df_1h):
    df_ind = add_indicators(df_raw.copy())
    if df_ind.empty:
        raise ValueError("Indicator computation failed — dataset too short.")

    df_1h_ind = add_indicators(df_1h.copy())
    if not df_1h_ind.empty:
        df_1h_ind["atr_pct"] = df_1h_ind["atr14"] / df_1h_ind["close"]
        df_1h_ind["atr_exp_median"] = (
            df_1h_ind["atr_pct"].expanding(min_periods=14).median()
        )
    else:
        df_1h_ind = None

    n = len(df_ind)
    trades             = []
    signal_log         = []
    cb_events          = []
    position           = None
    cooldown_until     = None
    consecutive_losses = 0
    cb_until           = None
    ema200_slope_blocked = 0  # counter for new filter

    for i in range(MIN_WARMUP, n - 1):
        window = df_ind.iloc[: i + 2]

        candle_open_time = df_ind.index[i]
        htf_cutoff       = candle_open_time.floor("h")
        df_htf_slice     = df_1h[df_1h.index < htf_cutoff]

        payload    = generate_signal(window, SYMBOL, TIMEFRAME, df_htf=df_htf_slice)
        signal     = payload["signal"]
        exec_candle = df_ind.iloc[i + 1]
        exec_price  = exec_candle["open"]
        exec_time   = exec_candle.name
        cb_active   = cb_until is not None and exec_time < cb_until

        log_entry = {
            "candle_time":     df_ind.index[i].isoformat(),
            "signal":          signal,
            "confidence":      payload["confidence"],
            "close":           float(df_ind.iloc[i]["close"]),
            "claude_decision": None,
            "claude_reason":   None,
            "circuit_breaker": cb_active,
        }

        if position is None:
            if signal == "BUY":
                if cooldown_until is not None and exec_time < cooldown_until:
                    log_entry["signal"] = "BUY_COOLDOWN"
                    signal_log.append(log_entry)
                    continue
                if cb_active:
                    cb_events[-1]["blocked_entries_count"] += 1
                    log_entry["signal"] = "BUY_CIRCUIT_BREAKER"
                    signal_log.append(log_entry)
                    continue

                # --- STANDARD regime filter (price > 1h EMA200) ---
                _regime_blocked = False
                if df_1h_ind is not None:
                    htf_mask = df_1h_ind.index < htf_cutoff
                    if htf_mask.any():
                        last_1h    = df_1h_ind[htf_mask].iloc[-1]
                        _1h_close  = float(last_1h["close"])
                        _1h_ema200 = float(last_1h["ema200"])
                        _regime_blocked = pd.notna(_1h_ema200) and _1h_close < _1h_ema200

                        # --- EXPERIMENT 001: EMA200 slope filter ---
                        # Block LONG if EMA200 is declining (bearish macro trend).
                        if not _regime_blocked:
                            htf_eligible = df_1h_ind[htf_mask]
                            if len(htf_eligible) > EMA200_SLOPE_LOOKBACK:
                                ema200_now  = float(htf_eligible.iloc[-1]["ema200"])
                                ema200_prev = float(htf_eligible.iloc[-(EMA200_SLOPE_LOOKBACK + 1)]["ema200"])
                                if pd.notna(ema200_now) and pd.notna(ema200_prev):
                                    if ema200_now < ema200_prev:
                                        _regime_blocked = True
                                        ema200_slope_blocked += 1

                if _regime_blocked:
                    log_entry["signal"] = "BUY_REGIME_BLOCKED"
                    signal_log.append(log_entry)
                    continue

                position = {
                    "entry_price":          exec_price,
                    "entry_time":           exec_time.isoformat(),
                    "break_even_triggered": False,
                    "direction":            "LONG",
                }

            elif signal == "SELL":
                if cooldown_until is not None and exec_time < cooldown_until:
                    log_entry["signal"] = "SELL_COOLDOWN"
                    signal_log.append(log_entry)
                    continue
                if cb_active:
                    cb_events[-1]["blocked_entries_count"] += 1
                    log_entry["signal"] = "SELL_CIRCUIT_BREAKER"
                    signal_log.append(log_entry)
                    continue
                position = {
                    "entry_price":          exec_price,
                    "entry_time":           exec_time.isoformat(),
                    "break_even_triggered": False,
                    "direction":            "SHORT",
                }

        else:
            entry       = position["entry_price"]
            direction   = position["direction"]
            candle_low  = float(exec_candle["low"])
            candle_high = float(exec_candle["high"])
            exit_price  = None
            exit_reason = None
            pct_return  = None

            if direction == "LONG":
                tp_price         = entry * (1 + TAKE_PROFIT_PCT / 100)
                be_trigger_price = entry * (1 + BREAK_EVEN_TRIGGER_PCT / 100)
                sl_price         = entry if position["break_even_triggered"] else entry * (1 - STOP_LOSS_PCT / 100)
                if exec_price <= sl_price:
                    exit_price, exit_reason = exec_price, "STOP_LOSS"
                elif exec_price >= tp_price:
                    exit_price, exit_reason = exec_price, "TAKE_PROFIT"
                else:
                    if not position["break_even_triggered"] and candle_high >= be_trigger_price:
                        position["break_even_triggered"] = True
                        sl_price = entry
                    if candle_low <= sl_price and candle_high >= tp_price:
                        exit_price, exit_reason = sl_price, "STOP_LOSS"
                    elif candle_low <= sl_price:
                        exit_price, exit_reason = sl_price, "STOP_LOSS"
                    elif candle_high >= tp_price:
                        exit_price, exit_reason = tp_price, "TAKE_PROFIT"
                    elif signal == "SELL":
                        exit_price, exit_reason = exec_price, "SELL"
                if exit_price is not None:
                    pct_return = (exit_price - entry) / entry * 100 - ROUND_TRIP_FEE_PCT

            else:  # SHORT
                tp_price         = entry * (1 - SHORT_TAKE_PROFIT_PCT / 100)
                be_trigger_price = entry * (1 - BREAK_EVEN_TRIGGER_PCT / 100)
                sl_price         = entry if position["break_even_triggered"] else entry * (1 + STOP_LOSS_PCT / 100)
                if exec_price >= sl_price:
                    exit_price, exit_reason = exec_price, "STOP_LOSS"
                elif exec_price <= tp_price:
                    exit_price, exit_reason = exec_price, "TAKE_PROFIT"
                else:
                    if not position["break_even_triggered"] and candle_low <= be_trigger_price:
                        position["break_even_triggered"] = True
                        sl_price = entry
                    if candle_high >= sl_price and candle_low <= tp_price:
                        exit_price, exit_reason = sl_price, "STOP_LOSS"
                    elif candle_high >= sl_price:
                        exit_price, exit_reason = sl_price, "STOP_LOSS"
                    elif candle_low <= tp_price:
                        exit_price, exit_reason = tp_price, "TAKE_PROFIT"
                    elif signal == "BUY":
                        exit_price, exit_reason = exec_price, "BUY"
                if exit_price is not None:
                    pct_return = (entry - exit_price) / entry * 100 - ROUND_TRIP_FEE_PCT

            if exit_price is not None:
                trades.append({
                    "entry_time":           position["entry_time"],
                    "exit_time":            exec_time.isoformat(),
                    "entry_price":          round(entry, 4),
                    "exit_price":           round(exit_price, 4),
                    "pct_return":           round(pct_return, 4),
                    "exit_reason":          exit_reason,
                    "break_even_triggered": position["break_even_triggered"],
                    "direction":            direction,
                })
                position       = None
                cooldown_until = exec_time + timedelta(minutes=45)
                if pct_return <= 0:
                    consecutive_losses += 1
                    if consecutive_losses >= CB_LOSS_THRESHOLD:
                        cb_start = exec_time
                        cb_end   = exec_time + timedelta(hours=CB_PAUSE_HOURS)
                        cb_until = cb_end
                        cb_events.append({
                            "circuit_breaker_triggered": True,
                            "circuit_breaker_start":     cb_start.isoformat(),
                            "circuit_breaker_end":       cb_end.isoformat(),
                            "blocked_entries_count":     0,
                        })
                        consecutive_losses = 0
                else:
                    consecutive_losses = 0

        signal_log.append(log_entry)

    if position is not None:
        last       = df_ind.iloc[-1]
        direction  = position["direction"]
        last_close = float(last["close"])
        entry      = position["entry_price"]
        if direction == "LONG":
            pct_return = (last_close - entry) / entry * 100 - ROUND_TRIP_FEE_PCT
        else:
            pct_return = (entry - last_close) / entry * 100 - ROUND_TRIP_FEE_PCT
        trades.append({
            "entry_time":           position["entry_time"],
            "exit_time":            last.name.isoformat(),
            "entry_price":          round(entry, 4),
            "exit_price":           round(last_close, 4),
            "pct_return":           round(pct_return, 4),
            "exit_reason":          "END_OF_DATA",
            "break_even_triggered": position["break_even_triggered"],
            "direction":            direction,
        })

    print(f"[exp001] EMA200 slope blocked additional LONGs: {ema200_slope_blocked}")
    return trades, signal_log, cb_events


def compute_summary(trades, df, signal_log, cb_events):
    n = len(trades)
    buy_signals    = sum(1 for s in signal_log if s["signal"] == "BUY")
    sell_signals   = sum(1 for s in signal_log if s["signal"] == "SELL")
    cb_blocked     = sum(1 for s in signal_log if s["signal"] in ("BUY_CIRCUIT_BREAKER", "SELL_CIRCUIT_BREAKER"))
    regime_blocked = sum(1 for s in signal_log if s["signal"] == "BUY_REGIME_BLOCKED")

    base = {
        "candles_evaluated":       len(df),
        "buy_signals_total":       buy_signals,
        "sell_signals_total":      sell_signals,
        "circuit_breaker_events":  len(cb_events),
        "circuit_breaker_blocked": cb_blocked,
        "regime_blocked_longs":    regime_blocked,
    }

    _empty_side = {"trades": 0, "wins": 0, "losses": 0, "win_rate_pct": 0.0,
                   "cumulative_return_pct": 0.0, "profit_factor": None}

    if n == 0:
        return {**base, "total_trades": 0, "wins": 0, "losses": 0,
                "win_rate_pct": 0.0, "cumulative_return_pct": 0.0,
                "avg_return_pct": 0.0, "best_trade_pct": 0.0,
                "worst_trade_pct": 0.0, "max_drawdown_pct": 0.0,
                "profit_factor": None, "expectancy_pct": 0.0,
                "avg_trade_duration_min": 0.0, "longest_win_streak": 0,
                "longest_loss_streak": 0, "long": _empty_side, "short": _empty_side}

    returns = [t["pct_return"] for t in trades]
    wins    = sum(1 for r in returns if r > 0)

    cumulative = 1.0
    for r in returns:
        cumulative *= 1 + r / 100
    cumulative_pct = (cumulative - 1) * 100

    equity = [1.0]
    for r in returns:
        equity.append(equity[-1] * (1 + r / 100))
    peak, max_dd = equity[0], 0.0
    for e in equity:
        if e > peak:
            peak = e
        dd = (peak - e) / peak * 100
        if dd > max_dd:
            max_dd = dd

    gross_profit  = sum(r for r in returns if r > 0)
    gross_loss    = abs(sum(r for r in returns if r < 0))
    profit_factor = round(gross_profit / gross_loss, 4) if gross_loss > 0 else None

    losses_count = n - wins
    avg_win   = gross_profit / wins         if wins         > 0 else 0.0
    avg_loss  = gross_loss   / losses_count if losses_count > 0 else 0.0
    expectancy = round((wins / n) * avg_win - (losses_count / n) * avg_loss, 4)

    durations = []
    for t in trades:
        entry_dt = datetime.fromisoformat(t["entry_time"])
        exit_dt  = datetime.fromisoformat(t["exit_time"])
        durations.append((exit_dt - entry_dt).total_seconds() / 60)
    avg_duration_min = round(sum(durations) / len(durations), 1)

    longest_win_streak = longest_loss_streak = 0
    cur_win = cur_loss = 0
    for r in returns:
        if r > 0:
            cur_win  += 1; cur_loss  = 0
        else:
            cur_loss += 1; cur_win   = 0
        longest_win_streak  = max(longest_win_streak,  cur_win)
        longest_loss_streak = max(longest_loss_streak, cur_loss)

    def _side_stats(side_trades):
        if not side_trades:
            return _empty_side
        rets = [t["pct_return"] for t in side_trades]
        w    = sum(1 for r in rets if r > 0)
        eq   = 1.0
        for r in rets:
            eq *= 1 + r / 100
        gp = sum(r for r in rets if r > 0)
        gl = abs(sum(r for r in rets if r < 0))
        return {
            "trades":                len(rets),
            "wins":                  w,
            "losses":                len(rets) - w,
            "win_rate_pct":          round(w / len(rets) * 100, 2),
            "cumulative_return_pct": round((eq - 1) * 100, 4),
            "profit_factor":         round(gp / gl, 4) if gl > 0 else None,
        }

    long_trades  = [t for t in trades if t.get("direction") == "LONG"]
    short_trades = [t for t in trades if t.get("direction") == "SHORT"]

    return {
        **base,
        "total_trades":           n,
        "wins":                   wins,
        "losses":                 n - wins,
        "win_rate_pct":           round(wins / n * 100, 2),
        "cumulative_return_pct":  round(cumulative_pct, 4),
        "avg_return_pct":         round(sum(returns) / n, 4),
        "best_trade_pct":         round(max(returns), 4),
        "worst_trade_pct":        round(min(returns), 4),
        "max_drawdown_pct":       round(max_dd, 4),
        "profit_factor":          profit_factor,
        "expectancy_pct":         expectancy,
        "avg_trade_duration_min": avg_duration_min,
        "longest_win_streak":     longest_win_streak,
        "longest_loss_streak":    longest_loss_streak,
        "long":                   _side_stats(long_trades),
        "short":                  _side_stats(short_trades),
    }


def compute_monthly_returns(trades):
    monthly = defaultdict(list)
    for t in trades:
        month = t["exit_time"][:7]
        monthly[month].append(t["pct_return"])
    rows = []
    for month in sorted(monthly.keys()):
        month_returns = monthly[month]
        equity = 1.0
        for r in month_returns:
            equity *= 1 + r / 100
        month_wins = sum(1 for r in month_returns if r > 0)
        rows.append({
            "month":      month,
            "trades":     len(month_returns),
            "wins":       month_wins,
            "losses":     len(month_returns) - month_wins,
            "return_pct": round((equity - 1) * 100, 4),
        })
    return rows


def save_results(summary, trades, signal_log, monthly, cb_events):
    Path(os.path.dirname(OUTPUT_PATH)).mkdir(parents=True, exist_ok=True)
    results = {
        "generated_at":              datetime.now(timezone.utc).isoformat(),
        "experiment":                "001_ema200_slope_filter",
        "symbol":                    SYMBOL,
        "timeframe":                 TIMEFRAME,
        "stop_loss_pct":             STOP_LOSS_PCT,
        "take_profit_pct":           TAKE_PROFIT_PCT,
        "break_even_trigger_pct":    BREAK_EVEN_TRIGGER_PCT,
        "fee_pct":                   ROUND_TRIP_FEE_PCT,
        "cb_loss_threshold":         CB_LOSS_THRESHOLD,
        "cb_pause_hours":            CB_PAUSE_HOURS,
        "regime_filter_long":        REGIME_FILTER_LONG,
        "ema200_slope_lookback":     EMA200_SLOPE_LOOKBACK,
        "summary":                   summary,
        "circuit_breaker_events":    cb_events,
        "monthly_returns":           monthly,
        "trades":                    trades,
        "signal_log":                signal_log,
    }
    with open(OUTPUT_PATH, "w") as f:
        json.dump(results, f, indent=2)
    print(f"[backtest] Results saved → {OUTPUT_PATH}")


def save_equity_curve(trades):
    equity = 1.0
    rows = []
    for i, t in enumerate(trades, 1):
        equity *= 1 + t["pct_return"] / 100
        rows.append({
            "trade_number":          i,
            "exit_time":             t["exit_time"],
            "trade_return_pct":      t["pct_return"],
            "cumulative_return_pct": round((equity - 1) * 100, 4),
            "equity_multiple":       round(equity, 6),
        })
    Path(os.path.dirname(EQUITY_CURVE_PATH)).mkdir(parents=True, exist_ok=True)
    with open(EQUITY_CURVE_PATH, "w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["trade_number", "exit_time", "trade_return_pct",
                           "cumulative_return_pct", "equity_multiple"],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"[backtest] Equity curve saved → {EQUITY_CURVE_PATH}")


def print_summary(summary, trades, cb_events):
    print()
    print("=" * 70)
    print(f"  ETH EXPERIMENT 001 — EMA200 Slope Filter   [{SYMBOL}]")
    print(f"  Dataset : {PATH_15M}")
    print(f"  Params  : SL={STOP_LOSS_PCT}%  TP_L={TAKE_PROFIT_PCT}%  TP_S={SHORT_TAKE_PROFIT_PCT}%  Fee={ROUND_TRIP_FEE_PCT}%")
    print(f"  Change  : LONG blocked if 1h EMA200 declining (lookback={EMA200_SLOPE_LOOKBACK}h)")
    print("=" * 70)
    print(f"  Candles evaluated      : {summary['candles_evaluated']}")
    print(f"  BUY signals            : {summary['buy_signals_total']}")
    print(f"  SELL signals           : {summary['sell_signals_total']}")
    print(f"  Circuit breaker events : {summary['circuit_breaker_events']}")
    print(f"  CB blocked entries     : {summary['circuit_breaker_blocked']}")
    print(f"  Regime blocked (LONG)  : {summary['regime_blocked_longs']}")
    print(f"  Total trades      : {summary['total_trades']}")
    print(f"  Wins / Losses     : {summary['wins']} / {summary['losses']}")
    print(f"  Win rate          : {summary['win_rate_pct']:.2f}%")
    print(f"  Cumulative return : {summary['cumulative_return_pct']:.4f}%")
    print(f"  Avg return/trade  : {summary['avg_return_pct']:.4f}%")
    print(f"  Best trade        : {summary['best_trade_pct']:.4f}%")
    print(f"  Worst trade       : {summary['worst_trade_pct']:.4f}%")
    print(f"  Max drawdown      : {summary['max_drawdown_pct']:.4f}%")
    pf = summary['profit_factor']
    print(f"  Profit factor     : {pf:.4f}" if pf else "  Profit factor     : N/A")
    print(f"  Expectancy        : {summary['expectancy_pct']:.4f}%")
    print(f"  Avg trade duration: {summary['avg_trade_duration_min']:.1f} min")
    print(f"  Longest win streak : {summary['longest_win_streak']}")
    print(f"  Longest loss streak: {summary['longest_loss_streak']}")
    print("=" * 70)
    for side_key, label in (("long", "LONG"), ("short", "SHORT")):
        s  = summary[side_key]
        pf = s["profit_factor"]
        pf_str = f"{pf:.4f}" if pf else "N/A"
        print(
            f"  {label:<5}  trades={s['trades']:>3}  wins={s['wins']:>3}  "
            f"losses={s['losses']:>3}  wr={s['win_rate_pct']:>6.2f}%  "
            f"cum={s['cumulative_return_pct']:>+8.4f}%  pf={pf_str}"
        )
    print("=" * 70)
    print()


def print_monthly_returns(monthly):
    print("  Monthly returns:")
    header = f"  {'Month':<10}  {'Trades':>6}  {'Wins':>5}  {'Losses':>6}  {'Return':>9}"
    print(header)
    print("  " + "-" * (len(header) - 2))
    for row in monthly:
        print(f"  {row['month']:<10}  {row['trades']:>6}  {row['wins']:>5}  "
              f"{row['losses']:>6}  {row['return_pct']:>+8.4f}%")
    print()


def main():
    print(f"[backtest] Loading 15m dataset : {PATH_15M}")
    df = load_dataset(PATH_15M)
    print(f"[backtest] {len(df)} candles ({df.index[0].isoformat()} → {df.index[-1].isoformat()})")

    print(f"[backtest] Loading 1h dataset  : {PATH_1H}")
    df_1h = load_dataset(PATH_1H)
    print(f"[backtest] {len(df_1h)} 1h candles")

    print(f"[backtest] Running ETH EXPERIMENT 001 (EMA200 slope filter) ...")
    trades, signal_log, cb_events = run_backtest(df, df_1h)

    summary = compute_summary(trades, df, signal_log, cb_events)
    monthly = compute_monthly_returns(trades)

    print_summary(summary, trades, cb_events)
    print_monthly_returns(monthly)

    save_results(summary, trades, signal_log, monthly, cb_events)
    save_equity_curve(trades)


if __name__ == "__main__":
    main()
