#!/usr/bin/env python3
"""Score yesterday's recommended ACTIONS (not views) for the recap's 行动反思.

For each action it compares "照做" (following it) with the natural alternative
on a notional position, and grades the action 好 / 一般 / 差.

Actions (Chinese label or English key):
  买进 BUY        size s = fraction of a standard position bought (default 1)
  加仓 ADD        size s = fraction added on top of a held position (default 0.5)
  持有不动 HOLD    held position kept
  不追 NO_CHASE    not held, chose not to chase; size s = position you would have bought (default 1)
  观望不买 WAIT    same as 不追
  减仓 TRIM       size x = fraction of the held position sold (required, e.g. 0.333)
  卖出清仓 SELL    whole held position sold

r = eval_close / ref_price - 1. Results are % of one standard position:
  action    照做        替代(alternative)  替代做法
  买进      s*r         0                 不买
  加仓      (1+s)*r     r                 只持有不加
  持有不动  r           0                 卖出清仓
  不追/观望 0           s*r               追进
  减仓      (1-x)*r     r                 全部持有
  卖出清仓  0           r                 全部持有
差值 = 照做 - 替代.

Grade: directional move m = +r for 买进/加仓/持有不动, -r for the others.
  thr = thr_pct if given, else 0.5 x atr_pct x sqrt(sessions) (sessions default 1),
        else --default-thr (1.0%).
  m >= thr -> 好 ; m <= -thr -> 差 ; otherwise 一般.

Input JSON:
{
  "eval_date": "2026-12-15",                 # US date of the close used
  "actions": [
    {"date": "2026-12-14", "asset": "AAPL", "action": "持有不动",
     "ref_price": 338.20,                    # price when the action was given (e.g. prior close)
     "close": 335.10,                        # optional; else --prices / --fetch
     "atr_pct": 1.8, "sessions": 1,          # optional, for the threshold
     "change_below": 334.0, "change_above": null,   # optional 改主意 triggers (close-confirmed)
     "horizon_end": "2026-12-18",            # optional; before it the grade is 暂评
     "symbol": "AAPL"}                       # optional data symbol for --fetch (e.g. BTC-USD)
  ]
}
Usage:
  python3 -I action_score.py actions.json [--prices prices.json | --fetch] [--md out.md] [--json out.json]
         [--scorecard scorecard.md]   # append rows to a running scorecard file
Missing prices are reported as 拿不到 and not graded. Never type in a price you did not fetch.
"""
import argparse
import json
import math
import os
import sys

ALIASES = {
    "买进": "BUY", "买入": "BUY", "BUY": "BUY",
    "加仓": "ADD", "追加": "ADD", "ADD": "ADD",
    "持有不动": "HOLD", "持有": "HOLD", "维持": "HOLD", "HOLD": "HOLD",
    "不追": "NO_CHASE", "NO_CHASE": "NO_CHASE",
    "观望不买": "WAIT", "观望": "WAIT", "WAIT": "WAIT",
    "减仓": "TRIM", "减持": "TRIM", "TRIM": "TRIM",
    "卖出清仓": "SELL", "卖出": "SELL", "清仓": "SELL", "SELL": "SELL",
}
LABEL = {"BUY": "买进", "ADD": "加仓", "HOLD": "持有不动", "NO_CHASE": "不追",
         "WAIT": "观望不买", "TRIM": "减仓", "SELL": "卖出清仓"}
ALT = {"BUY": "不买", "ADD": "只持有不加", "HOLD": "卖出清仓", "NO_CHASE": "追进",
       "WAIT": "买进", "TRIM": "全部持有", "SELL": "全部持有"}
DIRECTION = {"BUY": 1, "ADD": 1, "HOLD": 1, "NO_CHASE": -1, "WAIT": -1, "TRIM": -1, "SELL": -1}
DEFAULT_SIZE = {"BUY": 1.0, "ADD": 0.5, "NO_CHASE": 1.0, "WAIT": 1.0}


def norm_action(a):
    key = ALIASES.get(str(a).strip()) or ALIASES.get(str(a).strip().upper())
    if not key:
        raise ValueError(f"unknown action {a!r}; use one of {sorted(set(LABEL.values()))}")
    return key


def follow_alt(key, r, size):
    if key == "BUY":
        return size * r, 0.0
    if key == "ADD":
        return (1 + size) * r, r
    if key == "HOLD":
        return r, 0.0
    if key in ("NO_CHASE", "WAIT"):
        return 0.0, size * r
    if key == "TRIM":
        return (1 - size) * r, r
    if key == "SELL":
        return 0.0, r
    raise ValueError(key)


def threshold(item, default_thr):
    if item.get("thr_pct") is not None:
        return float(item["thr_pct"])
    if item.get("atr_pct") is not None:
        return 0.5 * float(item["atr_pct"]) * math.sqrt(max(1, int(item.get("sessions") or 1)))
    return default_thr


def score_one(item, close, eval_date, default_thr):
    key = norm_action(item["action"])
    out = {"date": item.get("date"), "asset": item["asset"], "action": LABEL[key],
           "alternative": ALT[key], "ref_price": item.get("ref_price"), "close": close}
    if key == "TRIM" and item.get("size") is None:
        raise ValueError(f"{item['asset']}: 减仓 needs size (fraction sold, e.g. 0.333)")
    size = float(item["size"]) if item.get("size") is not None else DEFAULT_SIZE.get(key, 1.0)
    out["size"] = size
    ref = item.get("ref_price")
    if close is None or ref in (None, 0):
        out.update(status="拿不到", grade="不评", note="缺评估价或参考价")
        return out
    r = close / float(ref) - 1
    fol, alt = follow_alt(key, r, size)
    thr = threshold(item, default_thr)
    move = DIRECTION[key] * r * 100
    grade = "好" if move >= thr else ("差" if move <= -thr else "一般")
    trig = []
    if item.get("change_below") is not None and close < float(item["change_below"]):
        trig.append(f"收盘 < {item['change_below']}")
    if item.get("change_above") is not None and close > float(item["change_above"]):
        trig.append(f"收盘 > {item['change_above']}")
    end = item.get("horizon_end")
    status = "暂评" if (end and eval_date and eval_date < end) else "终评"
    out.update(ret_pct=r * 100, follow_pct=fol * 100, alt_pct=alt * 100, diff_pct=(fol - alt) * 100,
               thr_pct=thr, grade=grade, triggered="；".join(trig) if trig else "否", status=status,
               eval_date=eval_date)
    return out


def fetch_closes(symbols):
    try:
        import yfinance as yf
    except ImportError:
        raise RuntimeError("yfinance not installed (python3 -m pip install yfinance)")
    res = {}
    for s in symbols:
        try:
            df = yf.Ticker(s).history(period="5d", interval="1d", auto_adjust=False)
            res[s] = (float(df["Close"].iloc[-1]), str(df.index[-1])[:10]) if len(df) else (None, None)
        except Exception:
            res[s] = (None, None)
    return res


def f(v, nd=2, sign=False):
    if v is None:
        return "—"
    return f"{v:+.{nd}f}" if sign else f"{v:,.{nd}f}"


ROW_HEADER = ("| 日期 | 标的 | 动作 | 仓位 | 参考价 | 评估价 | 涨跌% | 照做% | 替代做法 | 替代% | 差值% | 阈值% | 评级 | 状态 | 触发改主意 |\n"
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def rows_md(rows):
    out = []
    for x in rows:
        out.append(f"| {x.get('date') or '—'} | {x['asset']} | {x['action']} | {f(x.get('size'), 3)} | "
                   f"{f(x.get('ref_price'))} | {f(x.get('close'))} | {f(x.get('ret_pct'), sign=True)} | "
                   f"{f(x.get('follow_pct'), sign=True)} | {x['alternative']} | {f(x.get('alt_pct'), sign=True)} | "
                   f"{f(x.get('diff_pct'), sign=True)} | {f(x.get('thr_pct'))} | {x['grade']} | {x['status']} | "
                   f"{x.get('triggered', '—')} |")
    return out


def summary(rows):
    g = {"好": 0, "一般": 0, "差": 0, "不评": 0}
    for x in rows:
        g[x["grade"]] = g.get(x["grade"], 0) + 1
    graded = [x for x in rows if x["grade"] != "不评"]
    tot = sum(x["diff_pct"] for x in graded)
    return (f"动作 {len(rows)} 条：好 {g['好']}、一般 {g['一般']}、差 {g['差']}、不评 {g['不评']}；"
            f"照做比替代合计 {tot:+.2f}%（每条按一个标准仓位计）。")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("actions")
    ap.add_argument("--prices", help='JSON {"AAPL": 335.1, ...} of eval closes')
    ap.add_argument("--fetch", action="store_true", help="fetch latest daily close with yfinance")
    ap.add_argument("--eval-date", help="US date of the eval close (overrides file)")
    ap.add_argument("--default-thr", type=float, default=1.0)
    ap.add_argument("--md")
    ap.add_argument("--json")
    ap.add_argument("--scorecard", help="append rows to this markdown scorecard (header added if new)")
    a = ap.parse_args(argv)

    with open(a.actions, encoding="utf-8") as fh:
        spec = json.load(fh)
    items = spec["actions"] if isinstance(spec, dict) else spec
    eval_date = a.eval_date or (spec.get("eval_date") if isinstance(spec, dict) else None)
    prices = {}
    if a.prices:
        with open(a.prices, encoding="utf-8") as fh:
            prices = json.load(fh)
    fetched = {}
    if a.fetch:
        fetched = fetch_closes(sorted({i.get("symbol") or i["asset"] for i in items if i.get("close") is None}))

    rows = []
    for it in items:
        close = it.get("close")
        if close is None:
            close = prices.get(it["asset"])
        if close is None and fetched:
            c, d = fetched.get(it.get("symbol") or it["asset"], (None, None))
            close = c
            if d and not eval_date:
                eval_date = d
        rows.append(score_one(it, None if close is None else float(close), eval_date, a.default_thr))

    md = "\n".join([summary(rows), "", ROW_HEADER] + rows_md(rows)) + "\n"
    sys.stdout.write(md)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as fh:
            fh.write(md)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"eval_date": eval_date, "rows": rows}, fh, ensure_ascii=False, indent=2)
    if a.scorecard:
        new = not os.path.exists(a.scorecard) or os.path.getsize(a.scorecard) == 0
        with open(a.scorecard, "a", encoding="utf-8") as fh:
            if new:
                fh.write("# 行动记分卡\n\n" + ROW_HEADER + "\n")
            fh.write("\n".join(rows_md(rows)) + "\n")
    return 0 if all(x["grade"] != "不评" for x in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
