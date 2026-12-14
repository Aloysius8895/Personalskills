# Ingestion and storage in depth

Sources: FDE Ch5 (source systems), Ch6 (storage), Ch7 (ingestion), Appendix A (serialization/compression). **[Modern]** marks current practice added on top.

## Ingestion design dimensions (FDE Ch7)

| Dimension | Options | Question to settle |
|---|---|---|
| Boundedness | bounded (batch) / unbounded (stream) | All data is unbounded in reality; batch just cuts it into chunks. What latency does the consumer truly need? |
| Frequency | daily, hourly, micro-batch, real time | Cost and complexity rise as latency falls. |
| Sync vs async | synchronous (tightly coupled steps) / asynchronous (buffered, e.g., via a queue) | Can one slow step stall everything? |
| Pattern | push, pull, poll | Who initiates? Who handles retries? |
| Extraction | full snapshot / differential (incremental) / CDC | Can the source tell you what changed? Can you detect deletes? |
| Payload | kind, shape, size, schema, metadata | How will schema changes reach you? |
| Reliability | at-most-once, at-least-once, exactly-once | What does a duplicate or a gap cost downstream? |

### Batch considerations (FDE Ch7)
- **Snapshot vs differential**: snapshots are simple and catch deletes, but cost more; differentials are cheap but need a reliable change marker (updated_at, sequence, CDC).
- **ETL vs ELT**: ELT loads raw data first and transforms inside the warehouse/lakehouse. **[Modern]** ELT with dbt is the default in cloud stacks because compute is elastic and raw data stays replayable. ETL still fits when data must be cleaned or masked before landing (PII) or when the target is not a database.
- **Inserts/updates and batch size**: columnar warehouses hate many tiny writes; batch them. Many small files on a lake hurt too (see Uber Gen2 in cases.md).
- **Data migration**: move schema + data, validate counts and checksums, run old and new in parallel before cutover.

### Streaming considerations (FDE Ch7)
- **Schema evolution**: use a schema registry and compatible changes (add optional fields; don't rename/retype in place).
- **Late-arriving data**: decide a cutoff; event time vs ingestion time.
- **Ordering and multiple delivery**: most systems give at-least-once delivery and per-partition order only. Design consumers to be **idempotent** (dedupe on an event id, or upsert by key).
- **Replay**: keep the log long enough to rebuild state.
- **TTL and message size** limits.
- **Error handling**: send bad records to a **dead-letter queue**, alert, and fix; don't block the whole stream.

**[Modern] Delivery semantics in Kafka**: default is at-least-once; the idempotent producer and transactions (since Kafka 0.11) give exactly-once *inside* Kafka (read-process-write with offsets committed in the same transaction, consumers using `read_committed`). Writing to an external system still needs an idempotent sink or offsets stored with the output. Source: [Confluent docs: delivery semantics](https://docs.confluent.io/kafka/design/delivery-semantics.html).

**[Modern] Event time in stream processors**: engines like Apache Flink use **watermarks** to track event-time progress, and allowed lateness / side outputs for late events. See [Flink docs: timely stream processing](https://ci.apache.org/projects/flink/flink-docs-master/docs/concepts/time/).

### Ways to ingest (FDE Ch7)
Direct DB connection (JDBC/ODBC), CDC (log-based or query-based), APIs, message queues and event-streaming platforms, managed connectors, object storage drops, EDI, file exports (CSV/JSON/Parquet), SSH/SFTP, webhooks, web interfaces, scraping, transfer appliances, data sharing.

Practical file-format warnings (FDE Ch7): CSV has no types and many dialect problems (delimiters, quoting, encodings, newlines in fields). Prefer typed, self-describing formats (Parquet, Avro, ORC) when you control both ends. The Public Health England incident (cases.md) is a format-limit failure.

## Storage in depth (FDE Ch6)

- **Row vs columnar**: row formats suit OLTP and point lookups; columnar (Parquet, ORC, warehouse internals) suits scans and aggregates and compresses well.
- **Serialization formats**: CSV/JSON (human-readable, untyped), Avro (row, schema evolution, streaming), Parquet/ORC (columnar, analytics), Arrow (in-memory columnar).
- **Compression**: trade CPU for I/O; columnar data compresses far better.
- **Consistency**: strong vs eventual; know what your object store and catalog guarantee.
- **Indexes, partitioning and clustering**: in analytical systems you rarely use B-tree indexes; you **partition** (often by date) and **cluster/sort** so the engine can skip data. Over-partitioning creates many small files.
- **Separation of compute and storage**: storage is cheap and durable; compute is ephemeral and elastic. This is why cloud warehouses scale and why you can run many engines on one copy of data.
- **Retention and lifecycle**: classify hot/warm/cold; set TTLs; know legal holds and deletion duties (privacy law).
- **Single vs multitenant storage**: isolation vs efficiency.

### [Modern] Open table formats
A table format adds a metadata layer over files in object storage so they behave like a database table: atomic commits, snapshot isolation, schema evolution, partition handling, time travel, and row-level updates/deletes.
- **Apache Iceberg** started at Netflix to fix the problems of Hive-style tables on object stores (atomicity, isolation, safe schema evolution, slow listing) — see the [Apache Iceberg incubator proposal](https://cwiki.apache.org/confluence/display/INCUBATOR/IcebergProposal).
- **Delta Lake** and **Apache Hudi** solve the same class of problems; Hudi was built at Uber for upserts and incremental pulls (cases.md, Uber Gen3).
- Choose by engine support, catalog, and the update pattern you need. Catalogs (e.g., Hive Metastore, AWS Glue, Unity Catalog, Polaris, REST catalogs) matter as much as the format.

## Source system notes (FDE Ch5)

- OLTP databases: normalized, row-oriented, ACID; don't run heavy analytics on them. Read from a replica or via CDC.
- APIs: pagination, rate limits, auth expiry, changing schemas; store raw responses so you can reparse.
- Logs: resolution levels, structured vs unstructured; can be huge.
- Message queues vs event-streaming platforms: queues deliver and forget; streams (Kafka, Kinesis, Pub/Sub) keep an ordered, replayable log partitioned by key.
- Third-party data and data sharing: understand licensing and refresh guarantees.
- Whom you'll work with: source system owners. Agree on change notification, SLAs, and who fixes what. **[Modern]** formalize this as a data contract.
