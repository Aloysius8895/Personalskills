# Local practice stack (free, runs on a laptop)

One small pipeline that touches every lifecycle stage. Tested 2026-12-14 on Linux with Python 3,
PostgreSQL 16 (installed locally; the Docker command in step 1 was not run in that test), dlt 1.33,
DuckDB 2.0, dbt-core 1.12 + dbt-duckdb 1.11, Dagster 1.13.
See `../../references/tooling-by-stage.md` §5 for why each piece is here.

| Stage | Tool here | File |
|---|---|---|
| Generation (source) | PostgreSQL in Docker | `seed.sql`, `change.sql` |
| Ingestion | dlt (incremental, merge on primary key) | `ingest.py` |
| Storage | DuckDB file | `warehouse.duckdb` (created) |
| Transformation + quality | dbt: staging → dim/fact, data tests, 1 unit test | `shop_dbt/` |
| Orchestration | Dagster assets: ingest → dbt build | `orchestrate.py` |
| Serving | CSV export for Tableau Public / Excel | `serve.py` |

## Steps

1. Start a source database (needs Docker):
   `docker run -d --name practice-pg -e POSTGRES_PASSWORD=practice -p 5432:5432 postgres:17`
   then load the toy data: `docker exec -i practice-pg psql -U postgres < seed.sql`
   (No Docker? Any local Postgres works; set `SOURCE_URL` to it.)
2. Two virtual environments, because dbt and Dagster pin different `protobuf` versions and
   break each other in one environment:
   ```bash
   python3 -m venv .venv-pipeline && .venv-pipeline/bin/pip install -r requirements-ingest.txt -r requirements-orchestrate.txt
   python3 -m venv .venv-dbt && .venv-dbt/bin/pip install -r requirements-dbt.txt
   ```
3. Run everything once (Windows: use `.venv-pipeline\Scripts\activate` and set variables with `set`):
   ```bash
   source .venv-pipeline/bin/activate
   export DBT_BIN=$PWD/.venv-dbt/bin/dbt DAGSTER_HOME=$PWD/dagster_home && mkdir -p dagster_home
   dagster asset materialize -f orchestrate.py --select '*'
   ```
   Expect `RUN_SUCCESS`; dbt reports `PASS=10` (4 models, 5 data tests, 1 unit test).
4. Simulate day 2 and rerun step 3's last line:
   `docker exec -i practice-pg psql -U postgres < change.sql`
   `raw.orders` should hold 4 rows, not 5: the incremental run pulls only orders 11 and 13, and the merge upserts on `id`, so order 11 is updated in place instead of duplicated.
5. Serve: `python serve.py`, then open `exports/fct_orders.csv` in Tableau Public.
6. Optional UI: `dagster dev -f orchestrate.py` and open the address it prints.
7. To run dbt by hand, `cd shop_dbt` first, then `../.venv-dbt/bin/dbt build --profiles-dir .`
   (the DuckDB path `../warehouse.duckdb` is relative to where you run it; or set `DUCKDB_PATH`).

Clean up: `docker rm -f practice-pg`, delete `warehouse.duckdb` and `dagster_home/`.

## Things to try next (each maps to a reference file)

- Break it on purpose: insert an order for a customer that doesn't exist, rerun, watch the
  `relationships` test fail (quality-ops-security.md).
- Turn `dim_customer` into a type 2 dimension with a dbt snapshot, or with `scripts/scd2.py`
  (dimensional-modeling.md).
- Swap the source for an API with dlt's REST API source, or swap Dagster for Airflow's
  Docker Compose quick start (tooling-by-stage.md §2, §3).
- Add a `delete` in Postgres and notice incremental-by-timestamp cannot see it; that is the
  case for CDC with Debezium (ingestion-storage.md).
