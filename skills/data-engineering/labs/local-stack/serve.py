"""Serving: export the mart tables to CSV for a BI tool (e.g. Tableau Public, Excel)."""
import os
import duckdb

here = os.path.dirname(os.path.abspath(__file__))
db = os.environ.get("DUCKDB_PATH", os.path.join(here, "warehouse.duckdb"))
out = os.path.join(here, "exports")
os.makedirs(out, exist_ok=True)
con = duckdb.connect(db, read_only=True)
for table in ("dim_customer", "fct_orders"):
    path = os.path.join(out, f"{table}.csv")
    con.sql(f"copy main.{table} to '{path}' (header)")
    print("wrote", path)
