# Lifecycle and undercurrents

Source frame: Reis & Housley, *Fundamentals of Data Engineering* (FDE), Ch1–2, deepened in Ch5–9. Paraphrased; no quotes.

## What a data engineer does (FDE Ch1)

- Builds and runs the systems that take raw data and turn it into consistent, trustworthy information that analysts, data scientists, ML systems and apps can use.
- Sits between producers (apps, devices, vendors) and consumers. Upstream: software engineers, architects, DevOps. Downstream: analysts, data scientists, ML engineers, business.
- The job has drifted over time: data warehousing in the 1980s–90s, "big data" engineers on Hadoop/MapReduce in the 2000s–2010s, and since the late 2010s a focus on the whole lifecycle using managed, modular tools. The authors call the current role a **data lifecycle engineer**: less low-level plumbing, more data management, quality, cost and architecture.
- **Type A vs Type B** (FDE Ch1): Type A ("abstraction") assembles off-the-shelf and managed tools; Type B ("build") builds custom systems where data is the company's core advantage. Most teams need A first.
- **Data maturity** (FDE Ch1): stage 1 *starting with data* (prove value fast, avoid heavy custom builds), stage 2 *scaling with data* (formal practices, remove bottlenecks), stage 3 *leading with data* (self-service, automation, governance). What "good" looks like depends on the stage.

## The five lifecycle stages (FDE Ch2)

Generation → Storage → Ingestion → Transformation → Serving. Storage underpins all the others; the order is a mental model, not a strict sequence.

| Stage | Core questions to ask | FDE deep dive |
|---|---|---|
| **Generation** (source systems) | What system makes the data (OLTP DB, API, logs, events, IoT, SaaS)? How fast and how much? Who owns it? Is there a schema, and how does it change? Can I read it without hurting production? Will the owner warn me before changes? | Ch5 |
| **Storage** | Read/write speed needed? Will it be a bottleneck downstream? Hot, warm or cold data? Retention and compliance? Schema enforced or on read? Cost per TB and per query? | Ch6 |
| **Ingestion** | Batch or stream? Push, pull or poll? Full snapshot or incremental/CDC? How do I handle late, duplicate and out-of-order data? What happens when the source schema changes? | Ch7 |
| **Transformation** | What business logic, cleansing, typing, joins and modeling are needed? Batch SQL, Spark, or streaming? Where does the logic live and how is it tested? | Ch8 |
| **Serving** | Who uses it and for what: dashboards, ad hoc SQL, ML features, reverse ETL into apps? What freshness, latency and trust do they need? | Ch9 |

**Data lifecycle vs data engineering lifecycle** (FDE Ch2): the full data lifecycle includes things outside the engineer's direct work (e.g., what consumers do with analytics). The engineering lifecycle is the part data engineers own.

## The six undercurrents (FDE Ch2)

They cut across every stage. A pipeline that "works" but ignores them is not done.

1. **Security** — least privilege, encryption, secrets out of code, audit access. Security is people and process first, then tech (FDE Ch10).
2. **Data management** — governance, discoverability (catalog, metadata, lineage), accountability (an owner per dataset), data quality (accuracy, completeness, timeliness), master data, data modeling, integration, lifecycle/retention, privacy and ethics.
3. **DataOps** — apply DevOps/Agile/lean to data: automation (CI/CD for pipelines), observability and monitoring, incident response. Goal: fewer defects, faster recovery.
4. **Data architecture** — design that serves business needs now and can change later (see architecture.md).
5. **Orchestration** — coordinate jobs as a dependency graph (DAG) with schedules, retries, alerts and backfills (see quality-ops-security.md).
6. **Software engineering** — code quality, testing, version control, infrastructure as code, open source contributions, and "pipelines as code".

## Stage notes beyond Ch2 (Part II)

### Generation (FDE Ch5)
- Know the **types of time**: event time (it happened), ingestion time, process time, and processing duration. Most bugs in late data come from mixing them.
- **CRUD vs insert-only** sources: CRUD tables show only current state; insert-only (append) logs keep history but grow and need dedup.
- **CDC** reads the database's change log (e.g., binlog/WAL) to capture inserts, updates and deletes without heavy queries.
- **Logs and events** are cheap to produce and easy to break; ask for a schema.
- Treat the source team as partners: agree on what changes they will announce. Modern name: **data contracts** (see quality-ops-security.md).

### Storage (FDE Ch6)
- Raw ingredients: disk vs SSD vs RAM, network, serialization, compression, caching. Price and latency differ by orders of magnitude.
- Storage systems: file, block, object storage (S3, GCS, ADLS), HDFS, streaming storage, caches.
- Abstractions: data warehouse, data lake, lakehouse, data platform; separation of compute and storage; data catalog; data sharing; retention and storage tiers (hot/warm/cold).
- Object storage is the default lake substrate: cheap, durable, but objects are immutable and listing is slow, which is why table formats exist (see ingestion-storage.md).

### Ingestion, transformation, serving
See ingestion-storage.md and modeling-transformation-serving.md.

## The authors' outlook (FDE Ch11), with a 2026 check

- The lifecycle stays; tools get simpler and more managed; interoperability grows; "enterprisey" concerns (governance, quality, cost) become central; the line between analytics and applications blurs (live data stack, streaming, reverse ETL); spreadsheets stay a huge "dark matter" data source.
- **Modern check (2026):** open table formats (Iceberg, Delta, Hudi) and engines that read them did grow interoperability; semantic layers and metrics stores became common; AI/LLM workloads added new consumers (feature stores, vector search, RAG pipelines) but did not change the lifecycle. Treat any trend claim as dated and check current docs.
