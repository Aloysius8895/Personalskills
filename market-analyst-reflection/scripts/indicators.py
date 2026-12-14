#!/usr/bin/env python3
"""Technical indicators for the market analyst's pre-market and recap runs.

For each ticker: last close, SMA 20/50/200, RSI14 (Wilder), MACD 12/26/9,
ATR14 (Wilder), 20-session high/low, volume vs 20-session average.

Data: yfinance (free, may be delayed ~15 min) or local CSV files.
Math is pure Python, so the CSV path needs no third-party package.
If data cannot be fetched, the ticker is reported as an error with no numbers.
Never fill in a value by hand that this script could not compute.

Usage:
  python3 -I indicators.py NVDA AAPL TSLA BTC-USD ETH-USD
  python3 -I indicators.py NVDA --csv-dir ./data      # reads ./data/NVDA.csv
  python3 -I indicators.py NVDA --json out.json --md out.md

CSV columns (header, case-insensitive): Date,Open,High,Low,Close,Volume
Exit code: 0 all ok, 1 some tickers failed, 2 all failed.
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone, timedelta

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
    MYT = ZoneInfo("Asia/Kuala_Lumpur")
except Exception:  # pragma: no cover
    ET = timezone(timedelta(hours=-5))
    MYT = timezone(timedelta(hours=8))


# ---------- indicator math (pure Python) ----------

def sma(values, n):
    if len(values) < n:
        return None
    return sum(values[-n:]) / n


def ema_series(values, n):
    """EMA seeded with the SMA of the first n values. Returns list aligned to values (None before seed)."""
    out = [None] * len(values)
    if len(values) < n:
        return out
    k = 2.0 / (n + 1)
    e = sum(values[:n]) / n
    out[n - 1] = e
    for i in range(n, len(values)):
        e = values[i] * k + e * (1 - k)
        out[i] = e
    return out


def rsi_wilder(closes, n=14):
    if len(closes) < n + 1:
        return None
    gains, losses = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0.0))
        losses.append(max(-d, 0.0))
    ag = sum(gains[:n]) / n
    al = sum(losses[:n]) / n
    for i in range(n, len(gains)):
        ag = (ag * (n - 1) + gains[i]) / n
        al = (al * (n - 1) + losses[i]) / n
    if al == 0:
        return 100.0 if ag > 0 else 50.0
    rs = ag / al
    return 100.0 - 100.0 / (1.0 + rs)


def macd(closes, fast=12, slow=26, signal=9):
    if len(closes) < slow + signal - 1:
        return None
    ef = ema_series(closes, fast)
    es = ema_series(closes, slow)
    line = [ef[i] - es[i] for i in range(len(closes)) if es[i] is not None]
    sig = ema_series(line, signal)
    if sig[-1] is None:
        return None
    prev_hist = (line[-2] - sig[-2]) if len(line) >= 2 and sig[-2] is not None else None
    hist = line[-1] - sig[-1]
    return {"macd": line[-1], "signal": sig[-1], "hist": hist, "hist_prev": prev_hist}


def atr_wilder(highs, lows, closes, n=14):
    if len(closes) < n + 1:
        return None
    trs = []
    for i in range(1, len(closes)):
        trs.append(max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1])))
    a = sum(trs[:n]) / n
    for i in range(n, len(trs)):
        a = (a * (n - 1) + trs[i]) / n
    return a


def compute(bars):
    """bars: list of dicts with date, open, high, low, close, volume (oldest first)."""
    closes = [b["close"] for b in bars]
    highs = [b["high"] for b in bars]
    lows = [b["low"] for b in bars]
    vols = [b["volume"] for b in bars]
    last = closes[-1]
    out = {
        "last_date": bars[-1]["date"],
        "bars": len(bars),
        "close": last,
        "chg_1d_pct": (last / closes[-2] - 1) * 100 if len(closes) >= 2 and closes[-2] else None,
    }
    for n in (20, 50, 200):
        s = sma(closes, n)
        out[f"sma{n}"] = s
        out[f"vs_sma{n}_pct"] = (last / s - 1) * 100 if s else None
    out["rsi14"] = rsi_wilder(closes, 14)
    out["macd"] = macd(closes)
    a = atr_wilder(highs, lows, closes, 14)
    out["atr14"] = a
    out["atr14_pct"] = a / last * 100 if a and last else None
    if len(bars) >= 20:
        out["high20"] = max(highs[-20:])
        out["low20"] = min(lows[-20:])
    else:
        out["high20"] = out["low20"] = None
    if len(vols) >= 21 and any(vols[-21:-1]):
        avg = sum(vols[-21:-1]) / 20  # prior 20 sessions, excluding the last bar
        out["vol_vs_avg20"] = vols[-1] / avg if avg else None
    else:
        out["vol_vs_avg20"] = None
    return out


# ---------- data loading ----------

def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None  # drop NaN


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    bars = []
    for r in rows:
        k = {key.strip().lower(): val for key, val in r.items() if key}
        b = {"date": (k.get("date") or "")[:10], "open": _f(k.get("open")), "high": _f(k.get("high")),
             "low": _f(k.get("low")), "close": _f(k.get("close")), "volume": _f(k.get("volume")) or 0.0}
        if b["close"] is None or b["high"] is None or b["low"] is None:
            continue
        bars.append(b)
    bars.sort(key=lambda b: b["date"])
    return bars


def load_yf(ticker, period):
    try:
        import yfinance as yf  # noqa: import inside so CSV mode needs no package
    except ImportError:
        raise RuntimeError("yfinance not installed (python3 -m pip install yfinance)")
    df = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=False)
    if df is None or len(df) == 0:
        raise RuntimeError("no data returned (blocked, delisted or wrong symbol)")
    bars = []
    for idx, row in df.iterrows():
        b = {"date": str(idx)[:10], "open": _f(row.get("Open")), "high": _f(row.get("High")),
             "low": _f(row.get("Low")), "close": _f(row.get("Close")), "volume": _f(row.get("Volume")) or 0.0}
        if b["close"] is not None and b["high"] is not None and b["low"] is not None:
            bars.append(b)
    if not bars:
        raise RuntimeError("data returned but no usable rows")
    return bars


def is_crypto(t):
    return t.upper().endswith(("-USD", "-USDT"))


def partial_bar(ticker, last_date, now_utc):
    """True if the last bar is probably still forming (market open today)."""
    if is_crypto(ticker):
        return last_date == now_utc.strftime("%Y-%m-%d")
    now_et = now_utc.astimezone(ET)
    return last_date == now_et.strftime("%Y-%m-%d") and now_et.hour < 16


# ---------- output ----------

def fmt(v, nd=2):
    return "—" if v is None else f"{v:,.{nd}f}"


def to_markdown(meta, results):
    lines = [
        f"数据来源：{meta['source']}；取数时间 {meta['fetched_utc']} UTC（{meta['fetched_myt']} MYT）。"
        "免费数据可能延迟约 15 分钟。",
        "",
        "| 标的 | 日期 | 收盘 | 1日% | SMA20 | SMA50 | SMA200 | RSI14 | MACD/信号/柱 | ATR14 (%) | 20日高/低 | 量/20日均量 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    errors = []
    for t, r in results.items():
        if "error" in r:
            errors.append(f"- {t}：拿不到（{r['error']}）")
            continue
        m = r.get("macd") or {}
        date = r["last_date"] + ("（盘中未收）" if r.get("partial_bar") else "")
        lines.append(
            f"| {t} | {date} | {fmt(r['close'])} | {fmt(r['chg_1d_pct'])} | {fmt(r['sma20'])} | "
            f"{fmt(r['sma50'])} | {fmt(r['sma200'])} | {fmt(r['rsi14'], 1)} | "
            f"{fmt(m.get('macd'))}/{fmt(m.get('signal'))}/{fmt(m.get('hist'))} | "
            f"{fmt(r['atr14'])} ({fmt(r['atr14_pct'])}%) | {fmt(r['high20'])}/{fmt(r['low20'])} | "
            f"{fmt(r['vol_vs_avg20'])}× |")
    if errors:
        lines += ["", "拿不到的标的（不要手填数字）："] + errors
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tickers", nargs="+")
    ap.add_argument("--csv-dir", help="read <dir>/<TICKER>.csv instead of yfinance")
    ap.add_argument("--period", default="2y", help="yfinance history period (default 2y)")
    ap.add_argument("--json", help="write JSON to this path")
    ap.add_argument("--md", help="write markdown table to this path")
    a = ap.parse_args(argv)

    now = datetime.now(timezone.utc)
    source = f"CSV {os.path.abspath(a.csv_dir)}" if a.csv_dir else f"yfinance (Yahoo Finance) daily, period {a.period}"
    meta = {"source": source, "fetched_utc": now.strftime("%Y-%m-%d %H:%M"),
            "fetched_myt": now.astimezone(MYT).strftime("%Y-%m-%d %H:%M"),
            "note": "free data, may be delayed ~15 min"}
    results = {}
    for t in a.tickers:
        try:
            if a.csv_dir:
                p = os.path.join(a.csv_dir, f"{t}.csv")
                if not os.path.exists(p):
                    raise RuntimeError(f"file not found: {p}")
                bars = load_csv(p)
            else:
                bars = load_yf(t, a.period)
            if len(bars) < 2:
                raise RuntimeError("fewer than 2 bars")
            r = compute(bars)
            r["partial_bar"] = partial_bar(t, r["last_date"], now)
            if r["bars"] < 200:
                r["warning"] = f"only {r['bars']} bars; SMA200 needs 200"
            results[t] = r
        except Exception as e:  # report, never invent
            results[t] = {"error": f"{type(e).__name__}: {e}"}

    payload = {"meta": meta, "results": results}
    md = to_markdown(meta, results)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as fh:
            fh.write(md)
    sys.stdout.write(md)
    failed = sum(1 for r in results.values() if "error" in r)
    if failed == len(results):
        return 2
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
