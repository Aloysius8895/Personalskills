"""Tests for market-analyst-reflection/scripts. Run: python3 -I tests/test_scripts.py
Offline: uses known-answer series and a generated CSV fixture (no network)."""
import csv
import io
import json
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import indicators as ind  # noqa: E402
import action_score as sc  # noqa: E402
import drive_name as dn  # noqa: E402

# StockCharts' published Wilder RSI example (closes -> first RSI 70.53, then 66.32)
WILDER = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08,
          45.89, 46.03, 45.61, 46.28, 46.28]


def wjson(obj, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def rtext(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def synth_bars(n=260):
    bars = []
    for i in range(n):
        c = 100 + 10 * math.sin(i / 15) + i * 0.1
        bars.append({"date": f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}", "open": c - 0.5, "high": c + 1,
                     "low": c - 1, "close": c, "volume": 1000 + (500 if i == n - 1 else 0)})
    return bars


class Indicators(unittest.TestCase):
    def test_rsi_known_answer(self):
        self.assertAlmostEqual(ind.rsi_wilder(WILDER), 70.53, delta=0.1)
        self.assertAlmostEqual(ind.rsi_wilder(WILDER + [46.00]), 66.32, delta=0.1)

    def test_rsi_edges(self):
        self.assertEqual(ind.rsi_wilder(list(range(1, 20))), 100.0)
        self.assertIsNone(ind.rsi_wilder([1, 2, 3]))

    def test_sma_macd_atr(self):
        self.assertEqual(ind.sma([1, 2, 3, 4], 2), 3.5)
        self.assertIsNone(ind.sma([1], 2))
        m = ind.macd([50.0] * 60)
        self.assertAlmostEqual(m["macd"], 0.0)
        self.assertAlmostEqual(m["hist"], 0.0)
        # constant true range of 2 -> ATR 2
        self.assertAlmostEqual(ind.atr_wilder([11] * 30, [9] * 30, [10] * 30), 2.0)
        # rising series -> MACD line positive
        self.assertGreater(ind.macd([float(i) for i in range(60)])["macd"], 0)

    def test_compute_fields(self):
        r = ind.compute(synth_bars())
        for k in ("sma20", "sma50", "sma200", "rsi14", "atr14", "high20", "low20"):
            self.assertIsNotNone(r[k], k)
        self.assertAlmostEqual(r["vol_vs_avg20"], 1.5)
        self.assertAlmostEqual(r["atr14"], 2.0, delta=0.2)

    def test_cli_csv_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "FAKE.csv"), "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["Date", "Open", "High", "Low", "Close", "Volume"])
                for b in synth_bars():
                    w.writerow([b["date"], b["open"], b["high"], b["low"], b["close"], b["volume"]])
            out = os.path.join(d, "o.json")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = ind.main(["FAKE", "MISSING", "--csv-dir", d, "--json", out])
            self.assertEqual(code, 1)  # one ok, one failed
            text = buf.getvalue()
            self.assertIn("数据来源", text)
            self.assertIn("MISSING：拿不到", text)
            data = json.loads(rtext(out))
            self.assertIn("error", data["results"]["MISSING"])
            self.assertNotIn("close", data["results"]["MISSING"])
            with redirect_stdout(io.StringIO()):
                self.assertEqual(ind.main(["MISSING", "--csv-dir", d]), 2)


class ActionScore(unittest.TestCase):
    def s(self, action, ref, close, **kw):
        item = {"asset": "X", "action": action, "ref_price": ref, **kw}
        return sc.score_one(item, close, "2026-12-15", 1.0)

    def test_table(self):
        r = self.s("持有不动", 100, 103)  # +3%
        self.assertAlmostEqual(r["follow_pct"], 3); self.assertAlmostEqual(r["alt_pct"], 0)
        self.assertEqual(r["grade"], "好")
        r = self.s("减仓", 100, 97, size=1 / 3)  # -3%, trimmed a third
        self.assertAlmostEqual(r["follow_pct"], -2); self.assertAlmostEqual(r["diff_pct"], 1)
        self.assertEqual(r["grade"], "好")
        r = self.s("不追", 100, 105)  # missed a 5% rally
        self.assertAlmostEqual(r["alt_pct"], 5); self.assertEqual(r["grade"], "差")
        r = self.s("卖出清仓", 100, 99.5)  # within threshold
        self.assertEqual(r["grade"], "一般")
        r = self.s("买进", 100, 98, size=0.3)
        self.assertAlmostEqual(r["follow_pct"], -0.6); self.assertEqual(r["grade"], "差")
        r = self.s("加仓", 100, 102, size=0.5)
        self.assertAlmostEqual(r["follow_pct"], 3); self.assertAlmostEqual(r["alt_pct"], 2)

    def test_threshold_atr_and_trigger_and_status(self):
        r = self.s("持有不动", 100, 101.5, atr_pct=4, sessions=1)  # thr 2% -> 一般
        self.assertEqual(r["grade"], "一般"); self.assertAlmostEqual(r["thr_pct"], 2)
        r = self.s("持有不动", 100, 96, change_below=97, horizon_end="2026-12-18")
        self.assertIn("< 97", r["triggered"]); self.assertEqual(r["status"], "暂评")

    def test_missing_and_errors(self):
        r = self.s("持有", 100, None)
        self.assertEqual(r["grade"], "不评"); self.assertEqual(r["status"], "拿不到")
        with self.assertRaises(ValueError):
            self.s("减仓", 100, 99)  # size required
        with self.assertRaises(ValueError):
            self.s("随便", 100, 99)

    def test_cli_with_scorecard(self):
        with tempfile.TemporaryDirectory() as d:
            a = os.path.join(d, "a.json")
            wjson({"eval_date": "2026-12-15", "actions": [
                {"date": "2026-12-14", "asset": "AAPL", "action": "持有不动", "ref_price": 100, "close": 98},
                {"date": "2026-12-14", "asset": "BTC", "action": "观望不买", "ref_price": 100}]}, a)
            p = os.path.join(d, "p.json"); wjson({"BTC": 103}, p)
            card = os.path.join(d, "card.md")
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(sc.main([a, "--prices", p, "--scorecard", card]), 0)
            self.assertIn("动作 2 条：好 0、一般 0、差 2", buf.getvalue())
            with redirect_stdout(io.StringIO()):
                sc.main([a, "--prices", p, "--scorecard", card])
            text = rtext(card)
            self.assertEqual(text.count("# 行动记分卡"), 1)
            self.assertEqual(text.count("| AAPL |"), 2)


class DriveName(unittest.TestCase):
    def test_us_date(self):
        f = "%Y-%m-%d %H:%M"
        self.assertEqual(dn.name_for("premarket", datetime.strptime("2026-12-14 20:47", f)), "2026-12-14-premarket.md")
        self.assertEqual(dn.name_for("close", datetime.strptime("2026-12-15 08:13", f)), "2026-12-14-close.md")
        self.assertEqual(dn.name_for("reflection", datetime.strptime("2026-12-19 08:13", f)), "2026-12-18-reflection.md")
        self.assertEqual(dn.name_for("scorecard"), "action-scorecard.md")


if __name__ == "__main__":
    unittest.main(verbosity=1)
