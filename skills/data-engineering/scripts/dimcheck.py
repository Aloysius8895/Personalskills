#!/usr/bin/env python3
"""dimcheck: lint a dimensional model spec and print its bus matrix.

Usage:
    python3 dimcheck.py MODEL.json            # lint + bus matrix
    python3 dimcheck.py MODEL.json --matrix   # bus matrix only
    python3 dimcheck.py MODEL.json --json     # machine-readable findings

Spec format: see examples/retail_model.json. Standard library only.

Exit codes: 0 = no errors (warnings allowed), 1 = errors found, 2 = bad input.

Rules come from Kimball & Ross, The Data Warehouse Toolkit (2nd ed.):
grain first (Ch2), fact table types (Ch5), additivity (Ch1, Ch3),
conformed dimensions and bus matrix (Ch3), SCD types (Ch4),
surrogate keys (Ch2) and the "mistakes to avoid" list (Ch15).
"""
import json
import re
import sys

FACT_TYPES = {"transaction", "periodic_snapshot", "accumulating_snapshot", "factless"}
ADDITIVITY = {"additive", "semi-additive", "non-additive"}
SCD_KEYS = {"type0", "type1", "type2", "type3"}
TEXTY = re.compile(r"(comment|description|desc|note|remark|name|text|label)$", re.I)
ROLLUP = re.compile(r"^(total|ytd|mtd|qtd|cumulative|running|grand)_|_(total|ytd|mtd)$", re.I)
RATIO = re.compile(r"(ratio|rate|pct|percent|margin_pct|avg|average)", re.I)


class Findings:
    def __init__(self):
        self.items = []

    def add(self, level, where, rule, msg):
        self.items.append({"level": level, "where": where, "rule": rule, "msg": msg})

    def errors(self):
        return [i for i in self.items if i["level"] == "ERROR"]


def check_dimensions(spec, f):
    dims = spec.get("dimensions", {})
    if not dims:
        f.add("ERROR", "model", "no-dimensions", "No dimensions defined.")
    for name, d in dims.items():
        sk = d.get("surrogate_key")
        nk = d.get("natural_key", [])
        attrs = d.get("attributes", [])
        kind = d.get("kind", "standard")
        if not sk:
            f.add("ERROR", name, "surrogate-key",
                  "Dimension has no surrogate_key. Join facts on a meaningless integer key, "
                  "not on the operational key (Kimball Ch2; Ch15 mistake 5).")
        if kind not in ("junk", "date") and not nk:
            f.add("ERROR", name, "natural-key",
                  "No natural_key: you cannot match incoming source rows to existing dimension rows.")
        if sk and sk in nk:
            f.add("ERROR", name, "smart-key",
                  f"Surrogate key '{sk}' is also the natural key. Use a separate integer key (Ch15 mistake 5).")
        if not attrs:
            f.add("WARN", name, "thin-dimension",
                  "No descriptive attributes. Dimensions are the user interface of the warehouse; "
                  "add readable labels (Ch15 mistake 9) or treat it as a degenerate dimension.")
        scd = d.get("scd", {})
        bad = set(scd) - SCD_KEYS - {"default"}
        if bad:
            f.add("ERROR", name, "scd-keys", f"Unknown SCD keys {sorted(bad)}; use {sorted(SCD_KEYS)}.")
        seen = {}
        for t in SCD_KEYS:
            for col in scd.get(t, []):
                if col not in attrs:
                    f.add("ERROR", name, "scd-column", f"SCD {t} column '{col}' is not in attributes.")
                if col in seen:
                    f.add("ERROR", name, "scd-conflict",
                          f"Column '{col}' is listed as both {seen[col]} and {t}.")
                seen[col] = t
        untracked = [a for a in attrs if a not in seen]
        if attrs and untracked and "default" not in scd and kind != "date":
            f.add("WARN", name, "scd-undecided",
                  f"No SCD decision for {untracked}. Decide per attribute; "
                  "don't default to type 1 everywhere (Ch15 mistake 7).")
        if scd.get("type2") and not d.get("validity_columns"):
            f.add("WARN", name, "scd2-columns",
                  "Type 2 attributes but no validity_columns (e.g. valid_from, valid_to, is_current).")


def check_facts(spec, f):
    dims = spec.get("dimensions", {})
    facts = spec.get("facts", {})
    if not facts:
        f.add("ERROR", "model", "no-facts", "No fact tables defined.")
    for name, t in facts.items():
        for key in ("process", "grain", "type"):
            if not t.get(key):
                f.add("ERROR", name, f"missing-{key}",
                      f"Fact table has no '{key}'. Step order: process -> grain -> dimensions -> facts (Kimball Ch2).")
        ftype = t.get("type")
        if ftype and ftype not in FACT_TYPES:
            f.add("ERROR", name, "fact-type", f"type '{ftype}' not one of {sorted(FACT_TYPES)}.")
        grain = t.get("grain", "")
        if grain and not re.search(r"\b(one|1)\s+row\s+per\b", grain, re.I):
            f.add("WARN", name, "grain-wording",
                  "State the grain as 'one row per ...' so anyone can test it (Ch15 mistake 4).")
        fks = t.get("dimensions", {})
        if not fks and ftype != "factless":
            f.add("ERROR", name, "no-dimension-keys", "Fact table references no dimensions.")
        for fk, dname in fks.items():
            if dname not in dims:
                f.add("ERROR", name, "unknown-dimension", f"FK '{fk}' points to unknown dimension '{dname}'.")
        measures = t.get("measures", {})
        if ftype == "factless" and measures:
            f.add("WARN", name, "factless-measures", "Factless fact table declares measures; is the type right?")
        if ftype and ftype != "factless" and not measures:
            f.add("WARN", name, "no-measures", "No measures. If it only records events/coverage, use type 'factless'.")
        for m, add in measures.items():
            if add not in ADDITIVITY:
                f.add("ERROR", name, "additivity", f"Measure '{m}': additivity '{add}' not in {sorted(ADDITIVITY)}.")
            if TEXTY.search(m):
                f.add("WARN", name, "text-in-fact",
                      f"'{m}' looks like text. Descriptive text belongs in a dimension (Ch15 mistake 10).")
            if ROLLUP.search(m):
                f.add("ERROR", name, "mixed-grain",
                      f"'{m}' looks like a pre-aggregated total at a coarser grain. Summing it across rows "
                      "double counts; give each grain its own fact table (Ch15 mistake 4).")
            if add == "non-additive" and RATIO.search(m):
                f.add("WARN", name, "store-components",
                      f"'{m}' is a ratio. Store its numerator and denominator as additive measures "
                      "and compute the ratio at query time.")
        if ftype == "periodic_snapshot" and measures and "semi-additive" not in measures.values():
            f.add("WARN", name, "snapshot-additivity",
                  "Periodic snapshot with no semi-additive measure. Balances/levels usually can't be summed over time.")
        if ftype == "accumulating_snapshot":
            date_fks = [fk for fk, d in fks.items() if dims.get(d, {}).get("kind") == "date"]
            if len(date_fks) < 2:
                f.add("WARN", name, "milestone-dates",
                      "Accumulating snapshot should carry one date key per milestone (role-playing date dimension).")
    # conformance: same dimension used by several facts is the point of the bus matrix
    used = {}
    for name, t in facts.items():
        for d in t.get("dimensions", {}).values():
            used.setdefault(d, []).append(name)
    for d in dims:
        if d not in used:
            f.add("WARN", d, "unused-dimension", "Dimension is not used by any fact table.")


def bus_matrix(spec):
    dims = list(spec.get("dimensions", {}))
    facts = spec.get("facts", {})
    head = "| Business process (fact) | " + " | ".join(dims) + " |"
    sep = "|---|" + "|".join([":-:"] * len(dims)) + "|"
    rows = [head, sep]
    for name, t in facts.items():
        used = set(t.get("dimensions", {}).values())
        label = f"{t.get('process', name)} (`{name}`)"
        rows.append("| " + label + " | " + " | ".join("X" if d in used else "" for d in dims) + " |")
    return "\n".join(rows)


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as fh:
            spec = json.load(fh)
    except (OSError, json.JSONDecodeError) as e:
        print(f"cannot read spec: {e}", file=sys.stderr)
        return 2
    f = Findings()
    check_dimensions(spec, f)
    check_facts(spec, f)
    if "--json" in argv:
        print(json.dumps({"findings": f.items, "bus_matrix": bus_matrix(spec)}, indent=2))
    elif "--matrix" in argv:
        print(bus_matrix(spec))
    else:
        for i in f.items:
            print(f"[{i['level']}] {i['where']}: {i['rule']}: {i['msg']}")
        print(f"\n{len(f.errors())} error(s), {len(f.items) - len(f.errors())} warning(s)\n")
        print(bus_matrix(spec))
    return 1 if f.errors() else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
