# Tooling by lifecycle stage

Sources: FDE Ch4 (choosing technologies) for how to choose; FDE Ch5–9 for what each stage must do.
Every tool name, version and licence below is **[Modern]**, checked against official docs or PyPI on
2026-12-14 (links in §7). Tools change fast: recheck the version and licence before you commit to one.

How to use this file: first say which stage and which undercurrent the problem sits in
(`lifecycle.md`), then pick a *category* here, then a tool inside it. Picking the tool first is the
mistake FDE Ch4 warns about.

## 1. How to choose (FDE Ch4, in my own words)

| Question | What it means in practice |
|---|---|
| Can this team run it? | A 2-person team that adopts Kafka + Flink + Kubernetes spends its time operating tools, not shipping data. Match tools to skills you have or can hire. |
| How fast must we ship? | Prefer what gets value out this quarter; managed services trade money for speed. |
| Does it interoperate? | Open formats (Parquet, Iceberg/Delta), SQL, standard connectors and APIs keep later swaps cheap. |
| What does it really cost? | TCO = direct spend + people time. TOCO = what you can't do because you chose this. Watch cloud bills as they happen (FinOps). |
| Will it last? | Some things are *immutable* (object storage, SQL, Linux, Python). Many tools are *transitory*. Build on the first, hold the second loosely. |
| Where does it run? | On-prem, one cloud, hybrid, multicloud. Each move adds egress cost and ops work. |
| Build, buy, or open source? | Build only what gives you an edge. Open source can be community-run or backed by a company (commercial OSS); a company can change the licence (§6). |
| Monolith or modular? | One platform is simpler to run; separate tools are easier to swap. Most teams mix. |
| Serverless or servers? | Serverless is cheap when usage is spiky or small; steady heavy load is often cheaper on reserved capacity. |
| Benchmarks? | Vendor benchmarks are tuned for the vendor. Test on your own data and queries. |

[Inference] Default for a small team: managed where it's commodity (storage, warehouse, connectors
for SaaS), open source where you need control or it's free to run locally, and keep data in open
formats so the choice stays reversible.

## 2. Lifecycle stages

### Generation (source systems) — FDE Ch5

You rarely choose these; you negotiate access to them.

| Category | Examples | What to ask for |
|---|---|---|
| OLTP databases | PostgreSQL, MySQL, SQL Server, Oracle | Read replica, CDC permission (logical replication / binlog), a schema-change heads-up |
| Event producers | App events into Kafka, webhooks | A schema registry or data contract, event-time timestamp, unique event id |
| SaaS APIs | Stripe, Salesforce, HubSpot | Rate limits, incremental cursor field, how deletes show up |
| Files | CSV/Excel drops, SFTP, object storage | File naming, row counts or checksums, who to call when it's late |

### Ingestion — FDE Ch7

| Category | Open source / self-host | Managed | Pick when |
|---|---|---|---|
| Batch ELT connectors (GUI) | Airbyte OSS (installed with `abctl`; docs recommend 4+ CPUs, 8 GB RAM) | Fivetran, Airbyte Cloud | Many standard SaaS/DB sources; you'd rather configure than code |
| Batch ingestion as code | dlt (Python library: schema inference, incremental cursors, merge) | dlt's own paid offering | A few sources, you write Python, you want it in git and testable |
| CDC from databases | Debezium (reads the DB log, e.g. Postgres logical decoding with `pgoutput`; runs in Kafka Connect, or Debezium Server without Kafka) | Cloud CDC services, Fivetran/Airbyte CDC modes | You need deletes and every change, low latency, little load on the source |
| Event streaming transport | Apache Kafka (4.0+ runs without ZooKeeper, KRaft only) | Confluent Cloud, Amazon MSK, Amazon Kinesis, Google Pub/Sub | Many producers/consumers, replay, real-time consumers |
| Bulk file loads | Warehouse `COPY`/load jobs from object storage | Same, scheduled by the warehouse | Big files land on a schedule |

Rules of thumb: timestamp-based incremental pulls miss hard deletes (use CDC or a periodic full
snapshot compare); every load must be safe to rerun (merge on a key, not blind append).

### Storage — FDE Ch6

| Category | Open source / self-host | Managed | Pick when |
|---|---|---|---|
| Object storage | (self-hosted S3-compatible stores exist; check licence) | Amazon S3, Google Cloud Storage, Azure Blob/ADLS | Always the cheap, durable bottom layer of a lake/lakehouse |
| Open table formats | Apache Iceberg, Delta Lake, Apache Hudi (+ PyIceberg for Python) | Built into Snowflake, BigQuery, Databricks, AWS services | Many engines must read the same tables; you want ACID, time travel, schema evolution on files |
| Cloud warehouse | — | Snowflake, BigQuery, Amazon Redshift, Databricks SQL | SQL analytics for a team, elastic compute, little ops |
| Single-machine analytics | DuckDB (embedded, reads Parquet/CSV directly), PostgreSQL | MotherDuck (hosted DuckDB) | Learning, small data (fits one machine), CI tests, local dev |
| Real-time OLAP | ClickHouse, Apache Druid, Apache Pinot | Their cloud versions | Sub-second queries on fresh events for user-facing dashboards |

### Transformation — FDE Ch8

| Category | Open source / self-host | Managed | Pick when |
|---|---|---|---|
| SQL modeling in the warehouse | dbt v1 (Python `dbt-core` + adapter, e.g. `dbt-duckdb`); dbt v2 (Rust engine, released 2026-09-14): `dbt-oss` is Apache 2.0, the standard `dbt` CLI is free but not fully open source; v2 has DuckDB built in. SQLMesh is an Apache 2.0 alternative | dbt platform (paid seats) | Your data is in a warehouse/DuckDB and the logic is SQL: tests, docs, lineage, CI come with it |
| Distributed batch | Apache Spark (PySpark) | Databricks, Amazon EMR, Google Dataproc | Data too big for one machine, or heavy non-SQL logic |
| Single-node DataFrames | Polars, pandas, DuckDB Python API | — | Up to tens of GB on one machine; often faster and cheaper than a cluster |
| Stream processing | Apache Flink, Kafka Streams, Spark Structured Streaming | Amazon Managed Service for Apache Flink, Confluent Cloud for Flink, Databricks | Results must update within seconds; windows, joins on streams, event-time with watermarks |

Pick batch unless a consumer acts on the data within minutes (FDE Ch3: streaming costs more to run
and to debug). Micro-batch (every 5–15 minutes) covers most "near real time" asks.

### Serving — FDE Ch9

| Category | Open source / self-host | Managed | Pick when |
|---|---|---|---|
| BI and dashboards | Metabase (Docker, port 3000), Apache Superset | Tableau, Power BI, Looker, Metabase Cloud | People explore and read metrics |
| Semantic layer (metrics defined once) | Cube, dbt Semantic Layer (MetricFlow) | dbt platform, Looker (LookML) | Same metric in many tools must match (see case C5, Airbnb Minerva) |
| Reverse ETL | Write-back jobs in dlt/Python | Hightouch, Census | Push modeled data into CRM/ads/support tools |
| ML features | Feast (feature store) | Vertex AI / SageMaker / Databricks feature stores | Same features for training and online prediction |
| Data APIs / embedded analytics | A small API over the warehouse, or real-time OLAP | Cloud API gateways | Apps read data programmatically |

Note: Metabase's official drivers don't include DuckDB (community drivers exist). With a DuckDB
warehouse, export to CSV/Parquet for Tableau, or run the marts on Postgres for Metabase.

## 3. Undercurrents

### Orchestration

| Tool | Model | Notes |
|---|---|---|
| Apache Airflow 3.x (3.4.1 on PyPI) | Tasks in DAGs; *assets* trigger downstream DAGs when data updates | Biggest community and provider list. Docker Compose quick start is for learning only (docs: 4 GB RAM minimum, 8 GB better); production uses the Helm chart on Kubernetes. Managed: Astronomer, Amazon MWAA, Google Cloud Composer |
| Dagster (1.13) | Assets first: you declare tables, it works out the order | Strong fit with dbt and dlt, good local dev (`dagster dev` / `dg dev`). Local storage is temporary unless `DAGSTER_HOME` is set. Managed: Dagster+ |
| Prefect 3 (Apache 2.0) | Python functions as flows/tasks | Light to start with for Python-heavy jobs. Managed: Prefect Cloud |
| cron / cloud scheduler | Time only | Fine for one or two independent jobs; outgrow it once jobs depend on each other |

### Data quality and observability

| Tool | Licence / model | Pick when |
|---|---|---|
| dbt data tests + unit tests | Part of dbt | First line: `unique`, `not_null`, `relationships`, `accepted_values` on every key; unit tests for tricky logic |
| GX Core (Great Expectations, `pip install great_expectations`) | Apache 2.0 | Checks in Python pipelines or on DataFrames; Expectation Suites + Checkpoints |
| Soda Core | Moved from Apache 2.0 to Elastic License 2.0 (announced 2026-01-27): free to use inside your company, not to offer as a hosted service | YAML checks across many sources |
| Data observability platforms | Commercial (e.g. Monte Carlo) | Many tables, need automatic freshness/volume/schema anomaly alerts and lineage-based impact |

### Catalog, lineage, governance

| Tool | Notes |
|---|---|
| DataHub | Open source catalog with lineage; local try-out `datahub docker quickstart` (tested config in docs: 2 CPUs, 8 GB RAM, 13 GB disk) |
| OpenMetadata | Catalog + quality + lineage. Check the licence: its ingestion package on PyPI is under the Collate Community License, not Apache 2.0 |
| OpenLineage | Open standard for lineage events, emitted by Airflow, Spark, dbt integrations |
| Cloud catalogs | Databricks Unity Catalog, AWS Glue Data Catalog + Lake Formation, Google Dataplex |

### Security and IAM

Cloud IAM roles with least privilege; one service account per pipeline; secrets in a secrets manager
(HashiCorp Vault, AWS Secrets Manager, GCP Secret Manager) or environment variables, never in git;
column masking and row-level access in the warehouse for PII. (FDE Ch10; checklist in
`quality-ops-security.md`.)

### Infrastructure as code and CI/CD

| Tool | Notes |
|---|---|
| Terraform | HashiCorp moved it from MPL 2.0 to the Business Source License on 2023-08-10 (source-available, not open source) |
| OpenTofu | Linux Foundation fork of the last MPL-licensed Terraform; same workflow |
| GitHub Actions / GitLab CI | Run `dbt build` (or a slim CI on changed models) and pipeline unit tests on every pull request |
| Docker | Same environment on laptop, CI and servers |

### Cost (FinOps)

Know the pricing model before choosing: BigQuery bills scanned bytes on demand or reserved slots;
Snowflake bills warehouse running time; serverless bills per run. Set budgets and alerts, tag
resources by team/pipeline, auto-suspend idle compute, partition and cluster so queries scan less.
(Details in `architecture.md`.)

## 4. Quick picks by situation [Inference]

| Situation | Starting stack |
|---|---|
| Student / learning | Postgres → dlt → DuckDB → dbt → Dagster → CSV/Tableau or Metabase (§5, all free) |
| Startup, 1–3 data people, mostly SaaS sources | Fivetran or Airbyte → Snowflake/BigQuery → dbt → managed orchestrator (or the dbt platform scheduler) → BI tool |
| Larger team, lots of data, many engines | Object storage + Iceberg/Delta → Spark/Databricks or Snowflake/BigQuery → dbt → Airflow/Dagster → catalog (DataHub/Unity) → observability |
| Real-time product feature (fraud, live dashboard) | Debezium/app events → Kafka → Flink → real-time OLAP or a key-value store; keep a batch path for history and reprocessing |

## 5. Free local practice stack (tested)

Ready-to-run project: `labs/local-stack/` (see its README for exact commands). Tested 2026-12-14.

| Stage / undercurrent | Tool | What you practise |
|---|---|---|
| Generation | PostgreSQL (Docker `postgres:17`, or local) | OLTP source with `updated_at` |
| Ingestion | dlt `sql_database` source | Incremental cursor + merge on primary key = idempotent reruns |
| Storage | DuckDB file | Columnar analytics with no server |
| Transformation | dbt (`dbt-duckdb`) | staging → `dim_customer` / `fct_orders`, refunds as negative `net_amount` |
| Quality | dbt data tests + 1 unit test | unique / not_null / relationships; logic checked on fake rows |
| Orchestration | Dagster assets | ingest → dbt build dependency, run history |
| Serving | CSV export → Tableau Public (or Metabase on a Postgres warehouse) | Hand the mart to a consumer |

Steps in short: start Postgres and load `seed.sql` → make two venvs (pipeline, dbt) → run
`dagster asset materialize -f orchestrate.py --select '*'` → load `change.sql` and rerun → check
`raw.orders` has 4 rows, not 5 → `python serve.py`.

Lessons from the test run:

- dbt and Dagster in one virtual environment conflicted on `protobuf` (dbt needs < 7, Dagster pulled
  7). Separate environments fixed it. Same idea as FDE Ch4 on modular tools: isolate them.
- dlt and dbt send anonymous usage stats by default; `RUNTIME__DLTHUB_TELEMETRY=false` and
  `DBT_SEND_ANONYMOUS_USAGE_STATS=False` turn them off (both confirmed in the test: no outbound
  calls after setting them).
- dbt 1.12 warns on generic tests whose options aren't under `arguments:`; the lab uses the new form.
- Timestamp-incremental ingestion did not notice a hard delete. That gap is why CDC exists.

Next steps after it works: swap dlt for Airbyte (`abctl local install`), swap Dagster for the Airflow
Docker Compose quick start, add a dbt snapshot for SCD type 2, put DataHub on top for lineage.
These swaps were not run in the test.

## 6. Licence watch (FDE Ch4: build vs buy, community vs commercial OSS)

Recent changes worth knowing, because a licence change can turn a free choice into a cost or a
migration:

- Terraform → Business Source License (2023); OpenTofu forked under the Linux Foundation.
- Soda Core → Elastic License 2.0 (2026).
- dbt v2 (2026) split into `dbt` (free, not fully open source) and `dbt-oss` (Apache 2.0).
- OpenMetadata ingestion package ships under the Collate Community License.

Lesson: for each core tool, note who controls it, its licence today, and how you'd leave it.
Open formats in storage make leaving cheaper.

## 7. Sources (read 2026-12-14)

- Versions: PyPI JSON for apache-airflow 3.4.1, dagster 1.13.33, prefect 3.9.8, dbt-core 1.12.8,
  dbt-duckdb 1.11.1, duckdb 2.0.1, great-expectations 1.25.0, soda-core 4.34.0, apache-superset 6.1.0,
  pyiceberg 0.12.0, dlt 1.33.0, sqlmesh 0.237.0, acryl-datahub 1.9.0.5 (https://pypi.org/)
- Airbyte OSS quickstart: https://docs.airbyte.com/platform/using-airbyte/getting-started/oss-quickstart
- dlt SQL database tutorial: https://dlthub.com/docs/tutorial/sql-database
- Debezium PostgreSQL connector: https://debezium.io/documentation/reference/2.0/connectors/postgresql.html
- Debezium Server: https://debezium.io/documentation/reference/1.7/operations/debezium-server.html
- Kafka 4.0 release: https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
- dbt + DuckDB (v1 and v2): https://docs.getdbt.com/docs/local/connect-data-platform/duckdb-setup
- dbt v2 install (`dbt-oss`): https://docs.getdbt.com/docs/local/install-dbt-v2
- dbt vs dbt OSS: https://docs.getdbt.com/blog/comparing-dbt-and-dbt-oss
- DuckDB in dbt v2: https://duckdb.org/2026/09/22/dbt-fusion
- Airflow Docker Compose: https://airflow.apache.org/docs/apache-airflow/3.4.1/howto/docker-compose/index.html
- Airflow assets: https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/assets.html
- Dagster local: https://dagster.io/docs/deployment/oss/deployment-options/running-dagster-locally
- GX Core: https://docs.greatexpectations.io/docs/core/introduction/try_gx/
- Soda Core licence: https://soda.io/blog/soda-core-license-update-moving-to-elastic-license
- DataHub quickstart: https://docs.datahub.com/docs/quickstart
- Metabase on Docker: https://www.metabase.com/docs/latest/installation-and-operation/running-metabase-on-docker
- Metabase database drivers: https://www.metabase.com/docs/latest/databases/connecting
- OpenTofu manifesto (Terraform licence change): https://opentofu.org/manifesto
