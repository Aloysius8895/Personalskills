#!/usr/bin/env python3
"""End-to-end lab for the data-engineering skill tools (stdlib + SQLite only).

Builds a toy retail star schema the Kimball way, loads three days of source
changes through scd2.py, and runs the data quality checks the skill asks for.

    python3 tests/run_lab.py        # exit 0 when every check passes
"""
import json
import os
import sqlite3
import subprocess
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))


def run(cmd):
    return subprocess.run([sys.executable, "-I"] + cmd, capture_output=True, text=True)


def scd2_sql(load_date, deletes="ignore"):
    r = run([os.path.join(SCRIPTS, "scd2.py"), "--dim", "dim_product", "--staging", "stg_product",
             "--nk", "sku", "--type2", "brand,category", "--type1", "product_name",
             "--load-date", load_date, "--dialect", "sqlite", "--deletes", deletes])
    assert r.returncode == 0, r.stderr
    return r.stdout


def q(db, sql, *a):
    return db.execute(sql, a).fetchall()


def load_staging(db, rows):
    db.execute("DELETE FROM stg_product")
    db.executemany("INSERT INTO stg_product VALUES (?,?,?,?)", rows)


def load_facts(db, orders):
    # surrogate key lookup with a point-in-time join: valid_from <= order date < valid_to
    for oid, line, d, sku, store, qty, price in orders:
        pk = q(db, "SELECT product_key FROM dim_product WHERE sku=? AND valid_from<=? AND ?<valid_to", sku, d, d)
        sk = q(db, "SELECT store_key FROM dim_store WHERE store_code=?", store)
        dk = q(db, "SELECT date_key FROM dim_date WHERE full_date=?", d)
        db.execute("INSERT INTO src_order_line VALUES (?,?,?,?,?,?,?)", (oid, line, d, sku, store, qty, price))
        db.execute("INSERT INTO fct_sales_line VALUES (?,?,?,?,?,?,?,?)",
                   (dk[0][0], pk[0][0] if pk else -1, sk[0][0], oid, line, qty, round(qty * price, 2), price))


def main():
    # 1. lint the model specs
    good = run([os.path.join(SCRIPTS, "dimcheck.py"), os.path.join(SCRIPTS, "examples", "retail_model.json")])
    check("dimcheck: good model exits 0", good.returncode == 0, good.stdout)
    check("dimcheck: bus matrix printed", "| Point-of-sale retail sales" in good.stdout)
    bad = run([os.path.join(SCRIPTS, "dimcheck.py"), os.path.join(SCRIPTS, "examples", "bad_model.json"), "--json"])
    rules = {i["rule"] for i in json.loads(bad.stdout)["findings"]}
    check("dimcheck: bad model exits 1", bad.returncode == 1)
    for rule in ["smart-key", "mixed-grain", "text-in-fact", "unknown-dimension", "missing-grain",
                 "additivity", "scd-column", "grain-wording", "store-components"]:
        check(f"dimcheck: catches {rule}", rule in rules)

    # 2. build the star schema
    db = sqlite3.connect(":memory:")
    db.executescript("""
    CREATE TABLE dim_date (date_key INTEGER PRIMARY KEY, full_date TEXT UNIQUE, day_of_week TEXT, month INTEGER, is_weekend INTEGER);
    CREATE TABLE dim_product (product_key INTEGER PRIMARY KEY AUTOINCREMENT, sku TEXT, product_name TEXT,
        brand TEXT, category TEXT, valid_from TEXT, valid_to TEXT, is_current INTEGER);
    CREATE TABLE dim_store (store_key INTEGER PRIMARY KEY AUTOINCREMENT, store_code TEXT UNIQUE, store_name TEXT, city TEXT, state TEXT);
    CREATE TABLE stg_product (sku TEXT, product_name TEXT, brand TEXT, category TEXT);
    CREATE TABLE src_order_line (order_id TEXT, line_no INTEGER, order_date TEXT, sku TEXT, store_code TEXT, qty INTEGER, price REAL);
    CREATE TABLE fct_sales_line (date_key INTEGER, product_key INTEGER, store_key INTEGER, order_id TEXT, line_no INTEGER,
        quantity INTEGER, sales_amount REAL, unit_price REAL, PRIMARY KEY (order_id, line_no));
    """)
    d0 = date(2026, 12, 1)
    for i in range(31):
        d = d0 + timedelta(days=i)
        db.execute("INSERT INTO dim_date VALUES (?,?,?,?,?)",
                   (int(d.strftime("%Y%m%d")), d.isoformat(), d.strftime("%a"), d.month, int(d.weekday() >= 5)))
    db.executemany("INSERT INTO dim_store (store_code, store_name, city, state) VALUES (?,?,?,?)",
                   [("S1", "Subang Jaya", "Subang Jaya", "Selangor"), ("S2", "Bintulu", "Bintulu", "Sarawak")])

    # day 1: initial load
    load_staging(db, [("P1", "Kopi O 1kg", "BrewCo", "Beverage"), ("P2", "Roti 400g", "BakeIt", "Bakery")])
    db.executescript(scd2_sql("2026-12-01"))
    load_facts(db, [("O1", 1, "2026-12-01", "P1", "S1", 2, 18.50), ("O1", 2, "2026-12-01", "P2", "S1", 1, 4.20),
                    ("O2", 1, "2026-12-01", "P1", "S2", 1, 18.50)])
    check("day1: two current product rows", q(db, "SELECT COUNT(*) FROM dim_product WHERE is_current=1")[0][0] == 2)
    check("day1: first version starts 1900-01-01",
          q(db, "SELECT MIN(valid_from) FROM dim_product")[0][0] == "1900-01-01")

    # day 2: P1 recategorised (type 2), P2 name typo fixed (type 1), P3 is new
    load_staging(db, [("P1", "Kopi O 1kg", "BrewCo", "Grocery"), ("P2", "Roti Bun 400g", "BakeIt", "Bakery"),
                      ("P3", "Teh Tarik 3in1", "BrewCo", "Beverage")])
    db.executescript(scd2_sql("2026-12-02"))
    p1 = q(db, "SELECT category, valid_from, valid_to, is_current FROM dim_product WHERE sku='P1' ORDER BY valid_from")
    check("day2: type 2 change makes a second P1 row", len(p1) == 2, p1)
    check("day2: old P1 row expired at load date", p1[0][2:] == ("2026-12-02", 0), p1)
    check("day2: new P1 row current from load date", p1[1] == ("Grocery", "2026-12-02", "9999-12-31", 1), p1)
    p2 = q(db, "SELECT product_name FROM dim_product WHERE sku='P2'")
    check("day2: type 1 fix overwrites without a new row", p2 == [("Roti Bun 400g",)], p2)
    check("day2: new key P3 inserted once", q(db, "SELECT COUNT(*) FROM dim_product WHERE sku='P3'")[0][0] == 1)
    before = q(db, "SELECT * FROM dim_product ORDER BY product_key")
    db.executescript(scd2_sql("2026-12-02"))
    check("day2: rerun of same load changes nothing (idempotent)",
          q(db, "SELECT * FROM dim_product ORDER BY product_key") == before)
    load_facts(db, [("O3", 1, "2026-12-02", "P1", "S1", 3, 18.50), ("O3", 2, "2026-12-02", "P3", "S1", 2, 9.90)])

    # history is preserved: Dec 1 sales of P1 still roll up to the old category
    by_cat = dict(q(db, """SELECT p.category, SUM(f.sales_amount) FROM fct_sales_line f
                           JOIN dim_product p USING (product_key) WHERE f.date_key=20261201 GROUP BY 1"""))
    check("history: Dec 1 P1 sales stay in Beverage", by_cat.get("Beverage") == 55.5 and "Grocery" not in by_cat, by_cat)
    cur = dict(q(db, """SELECT c.category, SUM(f.sales_amount) FROM fct_sales_line f
                        JOIN dim_product p USING (product_key)
                        JOIN dim_product c ON c.sku = p.sku AND c.is_current = 1 GROUP BY 1"""))
    check("as-is view: all P1 sales regroup under current category", round(cur.get("Grocery", 0), 2) == 111.0, cur)

    # day 3: full snapshot without P2 -> expire it, keep its history
    load_staging(db, [("P1", "Kopi O 1kg", "BrewCo", "Grocery"), ("P3", "Teh Tarik 3in1", "BrewCo", "Beverage")])
    db.executescript(scd2_sql("2026-12-03", deletes="invalidate"))
    p2 = q(db, "SELECT valid_to, is_current FROM dim_product WHERE sku='P2'")
    check("day3: vanished key expired, not deleted", p2 == [("2026-12-03", 0)], p2)

    # 3. data quality checks the skill asks for
    check("dq: fact grain unique (order_id, line_no)",
          q(db, "SELECT COUNT(*) FROM (SELECT order_id, line_no FROM fct_sales_line GROUP BY 1,2 HAVING COUNT(*)>1)")[0][0] == 0)
    check("dq: no orphan product keys",
          q(db, "SELECT COUNT(*) FROM fct_sales_line f LEFT JOIN dim_product p USING (product_key) WHERE p.product_key IS NULL")[0][0] == 0)
    check("dq: fact reconciles to source",
          q(db, "SELECT ROUND(SUM(qty*price),2) FROM src_order_line")[0][0] == q(db, "SELECT ROUND(SUM(sales_amount),2) FROM fct_sales_line")[0][0])
    check("dq: at most one current row per key",
          q(db, "SELECT COUNT(*) FROM (SELECT sku FROM dim_product WHERE is_current=1 GROUP BY sku HAVING COUNT(*)>1)")[0][0] == 0)
    overlaps = q(db, """SELECT COUNT(*) FROM dim_product a JOIN dim_product b
                        ON a.sku=b.sku AND a.product_key<b.product_key
                        AND a.valid_from < b.valid_to AND b.valid_from < a.valid_to""")[0][0]
    check("dq: no overlapping validity windows", overlaps == 0)

    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
