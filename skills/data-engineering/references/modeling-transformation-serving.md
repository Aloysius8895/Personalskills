# Queries, modeling, transformation and serving

Sources: FDE Ch8 (queries, modeling, transformation) and Ch9 (serving). Dimensional modeling detail lives in dimensional-modeling.md.

## Queries (FDE Ch8)

- **Life of a query**: parse → plan/optimize → execute → return. The optimizer picks join order, scan methods and pushdowns.
- **Performance levers**: join on keys with matching types; pre-join or denormalize hot paths; prune scans (partitions, clustering, select only needed columns); avoid exploding joins (many-to-many fan-out); use `EXPLAIN`; manage commits/small files; know the engine's caching; aggregate early when it doesn't change the answer.
- **Fan-out bug**: joining a fact to another many-row table duplicates fact rows and inflates sums. Check row counts before and after every join.
- **Streaming queries**: windows (tumbling, sliding, session), watermarks, stream-table joins with state and TTL.

## Data modeling approaches (FDE Ch8)

Conceptual → logical → physical models. **Normalization** (1NF–3NF) removes redundancy and suits OLTP. Analytical models deliberately denormalize.

| Approach | Core idea | Strengths | Weaknesses |
|---|---|---|---|
| **Inmon** | Normalized enterprise data warehouse (3NF) as the integrated core; department data marts (often dimensional) built from it | Single integrated source of truth | Slow to deliver, heavy upfront design |
| **Kimball** | Business-process star schemas joined by conformed dimensions (bus architecture) | Fast value, easy for users, incremental | Needs discipline on conformance and grain |
| **Data Vault** | Hubs (business keys), links (relationships), satellites (descriptive history); insert-only, auditable | Handles many changing sources, full history, parallel loading | Not query-friendly; needs a presentation layer (often star) on top |
| **Wide denormalized tables / one big table (OBT)** | Pre-join everything into one wide table per subject | Simple queries; columnar engines handle wide tables well | Duplicated attributes, harder history (SCD), harder conformance, costly rebuilds |
| **No model** | Query raw data directly | Fast start | Logic duplicated in every query; numbers drift |

The authors' message: the model style matters less than having *a* model that reflects the business and is maintained. **[Modern]** a common layered pattern: raw/staging (source-shaped) → intermediate/integration → marts (star schemas or wide tables for serving). Names vary (bronze/silver/gold "medallion", or staging/intermediate/marts in dbt projects).

## Transformations (FDE Ch8)

- **Batch transformation patterns**: distributed joins (broadcast vs shuffle), ETL/ELT, SQL vs general-purpose code (use SQL where it expresses the logic; Python/Spark for what SQL can't do well), update patterns (truncate-and-reload, insert-only, upsert/merge, delete handling), schema updates, data wrangling.
- **Update patterns in columnar stores**: single-row updates are expensive; prefer batch `MERGE`, partition overwrite, or insert-only plus dedup views.
- **Materialized views, federation, virtualization**: compute once and reuse vs query in place.
- **Streaming transformations**: stream processing (Flink, Spark Structured Streaming, Kafka Streams), enrichment, stream-to-stream joins, windowed aggregates.

**[Modern] dbt as the transformation layer**
- Models are SQL `SELECT`s with dependencies (`ref`, `source`), materialized as view, table, incremental or ephemeral.
- **Incremental models** process only new/changed rows; think about late data (use a lookback window) and idempotency.
- **Snapshots** implement SCD type 2 (see dimensional-modeling.md).
- **Tests**: data tests (`unique`, `not_null`, `accepted_values`, `relationships`, custom SQL) run after build; **unit tests** (since dbt 1.8) check model logic on fixed inputs ([dbt unit tests](https://docs.getdbt.com/docs/build/unit-tests)); **model contracts** enforce column names/types at build time ([dbt model contracts](https://docs.getdbt.com/docs/mesh/govern/model-contracts)).

## Serving (FDE Ch9)

General considerations:
- **Trust is everything**: one wrong number can destroy confidence for months. Validate before you publish; tell users about incidents.
- **Use case and user**: who, what decision, how fresh, how fast, what tool.
- **Data products**: a dataset with an owner, documentation, SLA and a known consumer.
- **Self-service or not**: self-service works only with clean, documented, well-modeled data and users who want it.
- **Data definitions and logic**: define metrics once; the same metric must give the same number everywhere.

Serving targets:
- **Business analytics** (dashboards, reports, ad hoc), **operational analytics** (near-real-time monitoring), **embedded analytics** (inside customer-facing apps: strict latency and concurrency).
- **Machine learning**: what a data engineer should know: features, training vs serving skew, point-in-time correctness (no future leakage in joins), reproducible datasets. **[Modern]** feature stores and vector stores are serving targets too.
- Ways to serve: file exchange, databases, streaming systems, query federation, data sharing, **semantic and metrics layers**, notebooks, **reverse ETL** (push modeled data back into SaaS tools like CRM).

**[Modern] semantic layers**: define metrics in one place and compile them to SQL for every tool. Airbnb's Minerva is the classic case (cases.md); dbt's Semantic Layer (MetricFlow) and BI-tool semantic models do the same job.
