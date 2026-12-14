# Quality, DataOps, orchestration, security, cost

Sources: FDE Ch2 (undercurrents), Ch3 (principles 2, 8, 9), Ch10 (security and privacy). **[Modern]** marks current tooling.

## Data quality (FDE Ch2, data management)

Quality dimensions to test: **accuracy** (matches reality), **completeness** (nothing missing), **timeliness/freshness** (arrives when needed), plus validity (types, ranges, allowed values), uniqueness (grain holds) and consistency (same number in every place).

Minimum test set for any modeled table:
1. Grain uniqueness on the declared key.
2. Not-null on keys and required columns.
3. Referential integrity: every fact foreign key exists in its dimension (use an "unknown" row rather than nulls).
4. Accepted values / ranges for categorical and numeric columns.
5. Reconciliation: row counts and key sums match the source (or explain the difference).
6. Freshness: newest event time within the SLA.
7. For type 2 dimensions: one current row per natural key; no overlapping validity windows.

`tests/run_lab.py` shows checks 1, 3, 5 and 7 as runnable SQL.

**[Modern] tooling**: dbt data tests and unit tests, dbt model contracts (shape enforced at build time), Great Expectations / Soda style expectation suites, warehouse constraints where enforced. Run tests in CI on every change and in production after each load; block publishing when critical tests fail ("circuit breaker").

## Data contracts [Modern]

FDE Ch5 and Ch7 stress working with source owners on schema changes; the industry now formalizes that as a **data contract**: an agreement between producer and consumers covering schema, semantics, quality rules, SLA (freshness, availability), ownership and support channels.
- Open standard: **Open Data Contract Standard (ODCS)**, maintained by the Bitol project under the Linux Foundation AI & Data; sections include fundamentals, schema, data quality, SLA, team, roles, servers ([ODCS docs](https://bitol-io.github.io/open-data-contract-standard/latest/home), v3.2.0 when read on 2026-12-14).
- Enforce contracts in code: schema registry compatibility rules for streams, dbt model contracts for tables, CI checks that fail a producer's change if it breaks the contract.
- A contract is only useful if breaking it has a consequence (failed build, blocked deploy, alert to an owner).

## Observability (FDE Ch2 DataOps) [Modern names]

Watch five signals per important dataset: **freshness**, **volume** (row counts vs expected), **schema** (columns added/removed/retyped), **distribution** (null rates, value ranges, sudden shifts), **lineage** (what is upstream/downstream, who is affected). Alert the owner, not a shared channel nobody reads. Keep an incident log and do blameless postmortems (FDE Ch2 incident response).

## Orchestration (FDE Ch2, Ch4)

- An orchestrator runs jobs as a DAG with dependencies, schedules, retries, timeouts, alerts, backfills and history. It is not the same as a scheduler like cron (no dependencies, no state).
- Design tasks to be **idempotent** (rerun = same result) and **atomic** (all or nothing), parameterized by the logical date, so backfills are safe.
- **[Modern]** data-aware / asset-based scheduling: Airflow 3 renamed datasets to **assets**; a task declares assets as outlets and downstream DAGs can be scheduled on those assets ([Airflow docs: assets](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/assets.html)). Dagster is built around software-defined assets. Choose by team skills and what you need to observe (tasks vs data assets).

## DataOps (FDE Ch2)

Three pillars: **automation** (version control, CI/CD for pipeline code and models, infrastructure as code, environment parity dev/staging/prod), **observability and monitoring**, **incident response**. Small, frequent, tested changes beat big releases.

## Security and privacy (FDE Ch10)

- **People**: think negatively ("how could this leak?"), be appropriately paranoid, train everyone.
- **Process**: security as habit, not theater; active security (review access, simulate attacks); **least privilege** for humans and services; understand the cloud **shared responsibility** model; **back up your data and test restores**.
- **Technology**: patch and update; encryption at rest and in transit; logging, monitoring and alerting on access; restrict network access (no databases open to the internet); protect low-level details (credentials in secret managers, not code or notebooks).
- **Privacy**: minimize personal data, mask/tokenize PII early (often a reason for ETL over ELT), honour deletion rights, know which regulations apply (FDE preface names GDPR and CCPA).
- The GitLab 2017 incident (cases.md) is the canonical "untested backups" lesson.

## Plan for failure (FDE Ch3 principle 2)

- Set **RTO** and **RPO** per dataset and design to them.
- Keep raw data immutable and replayable so you can rebuild derived tables.
- Test restores on a schedule; monitor that backups actually ran and are non-empty.

## Cost / FinOps (FDE Ch3 principle 9, Ch4)

- Make cost visible per pipeline/team (tags, labels, query history).
- Main drivers: scanned bytes, always-on compute, full rebuilds, many small files, egress, duplicated storage.
- Fixes: partition/cluster pruning, incremental processing, auto-suspend, right-sized compute, retention policies and cold tiers, materialize only what is queried often.
- TCO vs TOCO: a cheap tool that locks you in may cost more later.
