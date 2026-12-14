"""Ingestion: copy Postgres tables into DuckDB with dlt (incremental + merge).

SOURCE_URL defaults to the Docker Postgres from README step 1.
DUCKDB_PATH defaults to ./warehouse.duckdb next to this file.
"""
import os
import dlt
from dlt.sources.sql_database import sql_database

here = os.path.dirname(os.path.abspath(__file__))
source_url = os.environ.get("SOURCE_URL", "postgresql+psycopg2://postgres:practice@localhost:5432/postgres")
duckdb_path = os.environ.get("DUCKDB_PATH", os.path.join(here, "warehouse.duckdb"))

src = sql_database(source_url).with_resources("customers", "orders")
# Only pull rows changed since the last run, and upsert them on the primary key,
# so a rerun never duplicates rows (FDE Ch7: incremental extraction, idempotency).
src.orders.apply_hints(incremental=dlt.sources.incremental("updated_at"),
                       primary_key="id", write_disposition="merge")
src.customers.apply_hints(incremental=dlt.sources.incremental("updated_at"),
                          primary_key="id", write_disposition="merge")

pipeline = dlt.pipeline(pipeline_name="shop",
                        destination=dlt.destinations.duckdb(duckdb_path),
                        dataset_name="raw")
print(pipeline.run(src))
