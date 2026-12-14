# Decision checklists

Each checklist says where the idea comes from. **[Inference]** = practical synthesis, not a rule stated in either book.

## 1. Batch vs streaming (FDE Ch3, Ch7, Ch8)

Ask in order:
1. What decision or action uses this data, and how stale can it be? If hours are fine → batch.
2. Does someone or something **act** within seconds/minutes (fraud block, alerting, live pricing, operational dashboard)? → streaming or micro-batch.
3. Is the source already a stream (events, CDC, IoT)? Streaming ingestion with batch transformation is a common middle ground.
4. Can the team run and debug stateful streaming (watermarks, late data, exactly-once, replay)? If not, start with micro-batch.
5. Cost: always-on stream compute vs scheduled batch.
6. Correctness: do you need to reprocess history? Keep a replayable log (Kappa) or raw storage.

Default **[Inference]**: batch or micro-batch unless step 2 is a clear yes. Don't build a streaming system for a dashboard looked at once a day.

## 2. Warehouse vs lake vs lakehouse (FDE Ch3, Ch6) + [Modern]

| If… | Lean towards |
|---|---|
| Mostly SQL/BI users, structured data, small team, want managed service | Cloud warehouse |
| Lots of semi/unstructured data, ML/data science on raw files, multiple engines | Lake or lakehouse |
| Need BI and ML on one copy of data, updates/deletes on lake data, open formats to avoid lock-in | Lakehouse with an open table format (Iceberg/Delta/Hudi) |
| Strict governance, row/column security, many casual users | Warehouse or lakehouse with a strong catalog |

Also check: team skills, existing cloud, egress costs, catalog story, and whether the "decision" is reversible (FDE Ch3 principle 7).

## 3. Declaring the grain (DWT Ch2, Ch15)

1. Name the business process (a measurement event).
2. Write the grain as "one row per …" in business words.
3. Prefer the most atomic grain the source provides.
4. Test each proposed dimension: does it have exactly one value per row? If not, it's a different grain (or needs a bridge).
5. Test each proposed fact: is it measured at this grain? Totals, YTD values or header-level amounts at line grain → move or allocate.
6. Different grains → different fact tables.
7. Write a uniqueness test for the grain key.

## 4. Which fact table type (DWT Ch5)

- Discrete events you count or sum → **transaction**.
- Levels/balances measured regularly (inventory, account balance) → **periodic snapshot**; mark balances semi-additive.
- A process with known milestones and durations (order → ship → deliver; application → admit → enrol) → **accumulating snapshot** with one date key per milestone and lag facts.
- Events or coverage with nothing to measure → **factless**.

## 5. Which SCD type (DWT Ch4) + [Modern]

For **each attribute** ask:
1. Is a change a correction of an error? → type 1.
2. Do reports need facts grouped by the value that was true at the time? → type 2.
3. Do users want old and new side by side for one known reorganization? → type 3.
4. Need both "as was" and "as is"? → type 2 plus a type 1 current-value column (hybrid).
5. Does it change often (scores, bands, age)? → minidimension, not type 2 on the main dimension.
6. Must never change (original signup date)? → treat as fixed (later Kimball naming: type 0).
Implementation: dbt snapshots (timestamp strategy when there's a trustworthy `updated_at`, else check strategy) or a MERGE / `scripts/scd2.py`. If every intermediate change matters, snapshots between runs miss it → use CDC history.

## 6. Star schema vs one big table vs Data Vault (FDE Ch8, DWT) [Inference]

- Several business processes share entities and you need consistent cross-process numbers → **star with conformed dimensions** as the core.
- Many volatile sources, audit requirements, need to load fast and decide meaning later → **Data Vault** in the integration layer, stars on top.
- One consumer, one subject, no history needs → **wide table** is fine.
- Commonly: star core + wide tables / semantic layer for consumers.

## 7. ETL vs ELT (FDE Ch7, Ch8) + [Modern]

ELT when the target is an elastic warehouse/lakehouse and raw data may be kept. ETL (or "EtLT": light cleaning before load) when PII must be masked before landing, the target can't transform, or data volume must be cut before transfer.

## 8. Full reload vs incremental (FDE Ch7, Ch8) [Inference]

Full reload when the table is small, the source can't tell you what changed, or you need to catch deletes cheaply. Incremental when large and there is a reliable change marker; add a lookback window for late data, make the load idempotent (MERGE on key), and schedule a periodic full refresh or reconciliation.

## 9. Snapshot vs CDC extraction (FDE Ch5, Ch7)

CDC when you need every change, deletes, low latency, or minimal load on the source. Snapshot/differential queries when CDC isn't available or the table is small. Watch: CDC needs log retention, ordering per key, and schema change handling.

## 10. Build vs buy (FDE Ch4)

Buy/managed/OSS unless it's a source of competitive advantage *and* you have the team to run it. For OSS check maintenance activity and the managed option. Count TOCO (lock-in), not only license price.

## 11. Pipeline design review (all chapters) [Inference]

Before shipping a pipeline, answer each:
- **Purpose**: which consumer, which decision, what SLA (freshness, availability)?
- **Source**: owner, schema, change notification, contract, PII?
- **Ingestion**: batch/stream, full/incremental/CDC, idempotent, dedup key, late-data rule, dead-letter path?
- **Storage**: format (Parquet/table format), partitioning, retention, cost estimate?
- **Transformation**: model layer, grain declared, tests, code in version control, reviewed?
- **Serving**: where users read it, metric definitions in one place, access control?
- **Undercurrents**: security (least privilege, secrets), data management (catalog entry, owner, lineage), DataOps (CI, alerts, runbook), orchestration (retries, backfill), RTO/RPO and tested restore, cost tags.

## 12. Dimensional model review (DWT Ch10 "design review", Ch15)

Run `python3 scripts/dimcheck.py model.json` and then check by hand: grain sentence per fact; additivity per measure; conformed dimensions across facts (bus matrix); surrogate keys; SCD decision per attribute; date dimension with business calendar; unknown members; no text in facts; no mixed grains; hierarchies flattened.
