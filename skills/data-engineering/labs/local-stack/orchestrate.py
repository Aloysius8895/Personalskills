"""Orchestration: two Dagster assets, ingest then dbt build.

Run once:  dagster asset materialize -f orchestrate.py --select '*'
UI:        dagster dev -f orchestrate.py
"""
import os
import subprocess
import dagster as dg

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = {**os.environ,
       "RUNTIME__DLTHUB_TELEMETRY": "false",
       "DBT_SEND_ANONYMOUS_USAGE_STATS": "False"}
DBT = os.environ.get("DBT_BIN", "dbt")  # path to dbt if it lives in its own venv


@dg.asset
def raw_shop():
    """Postgres -> DuckDB raw schema (dlt, incremental merge)."""
    subprocess.run(["python", "ingest.py"], check=True, cwd=HERE, env=ENV)


@dg.asset(deps=[raw_shop])
def shop_marts():
    """dbt build: staging views, dim/fact tables, data tests and a unit test."""
    subprocess.run([DBT, "build", "--profiles-dir", "."], check=True,
                   cwd=os.path.join(HERE, "shop_dbt"), env=ENV)


defs = dg.Definitions(assets=[raw_shop, shop_marts])
