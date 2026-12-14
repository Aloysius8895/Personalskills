#!/usr/bin/env python3
"""Print the Drive file name for a report, using the US Eastern date.

Pre-market (20:47 MYT) and recap (08:13 MYT next morning) both map to the
US trading day they are about, which is the ET calendar date at run time.

  python3 -I drive_name.py premarket            -> 2026-12-14-premarket.md
  python3 -I drive_name.py close                -> 2026-12-14-close.md
  python3 -I drive_name.py reflection --at "2026-12-15 08:13"   (time in MYT)
Kinds: premarket, close, reflection, scorecard (scorecard -> action-scorecard.md, no date).
"""
import argparse
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

MYT = ZoneInfo("Asia/Kuala_Lumpur")
ET = ZoneInfo("America/New_York")
KINDS = ("premarket", "close", "reflection", "scorecard")


def name_for(kind, at_myt=None):
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    if kind == "scorecard":
        return "action-scorecard.md"
    now = at_myt.replace(tzinfo=MYT) if at_myt else datetime.now(timezone.utc)
    us_date = now.astimezone(ET).strftime("%Y-%m-%d")
    return f"{us_date}-{kind}.md"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=KINDS)
    ap.add_argument("--at", help='run time in MYT, "YYYY-MM-DD HH:MM" (default now)')
    a = ap.parse_args(argv)
    at = datetime.strptime(a.at, "%Y-%m-%d %H:%M") if a.at else None
    print(name_for(a.kind, at))
    return 0


if __name__ == "__main__":
    sys.exit(main())
