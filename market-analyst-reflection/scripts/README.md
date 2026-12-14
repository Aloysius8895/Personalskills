# market-analyst-reflection scripts

Helper tools for the scheduled pre-market and recap runs. Python 3.9+, standard library only, plus `yfinance` when fetching live data. Run each with `python3 -I`.

| Script | What it does |
|---|---|
| `indicators.py` | SMA 20/50/200, RSI14 (Wilder), MACD 12/26/9, ATR14 (Wilder), 20-session high/low, volume vs 20-session average. Markdown table + optional JSON, with data source and fetch time (UTC and MYT). Flags a last bar that is still forming. Reads yfinance or `--csv-dir` files. |
| `action_score.py` | Scores the previous day's actions (买进 / 加仓 / 持有不动 / 不追 / 观望不买 / 减仓 x / 卖出清仓) against the natural alternative on one standard position and grades each 好 / 一般 / 差 (threshold 0.5 × ATR14%). Can append rows to a running scorecard. Input format is in the script's docstring. |
| `drive_name.py` | Drive file name by US Eastern date: `YYYY-MM-DD-premarket.md`, `-close.md`, `-reflection.md`, or `action-scorecard.md`. |

When data is blocked or missing, the scripts list the ticker as 拿不到 and exit non-zero (`indicators.py`: 1 if some failed, 2 if all failed; `action_score.py`: 1 if any action could not be graded). They never print a made-up number.

Tests (offline, no network): `python3 -I ../tests/test_scripts.py` from this folder, or `python3 -I market-analyst-reflection/tests/test_scripts.py` from the repo root. They cover a published Wilder RSI example (70.53), MACD/ATR/SMA edge cases, CSV and missing-data paths, every action type, thresholds, triggers, scorecard append, and Drive names.
