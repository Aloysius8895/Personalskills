# Real cases

Each case: what happened (from the cited source), where it sits in the lifecycle, the book ideas it shows, and a practice question. Facts are from the linked source as read on the date given; the "lessons" are our analysis. Add new cases with the template at the end.

---

## C1. Uber's big data platform, Gen 1 → Gen 4 (2014–2018)

- **Source**: Uber Engineering blog, "Uber's Big Data Platform: 100+ Petabytes with Minute Latency", 2018-10-17, team led by Reza Shiftehfar — https://www.uber.com/blog/uber-big-data-platform/ (read 2026-12-14).
- **What happened**:
  - *Gen 1*: data in MySQL/PostgreSQL, copied by ad hoc ETL into a Vertica warehouse with a SQL interface. Problems: fragile JSON ingestion broke when producers changed data; cost pressure led to deleting old data; little horizontal scale; the same data ingested several times.
  - *Gen 2*: Hadoop data lake. Raw data ingested once, stored as Parquet with a central schema service; Hive, Presto and Spark on top; only critical tables copied to the warehouse. New problems: many small files strained HDFS; data landed only every ~24 hours; snapshot ingestion took 20+ hours; HDFS/Parquet couldn't update records.
  - *Gen 3*: built **Hudi** for upserts and incremental pulls, Kafka changelogs, mini-batch ingestion. Latency fell from 24 hours to under 1 hour.
  - *Gen 4 (planned)*: data quality (schema checks, semantic validation), efficiency, scalability; targets of minutes.
- **Lifecycle**: generation (OLTP sources), ingestion (snapshot → incremental/CDC), storage (warehouse → lake → table format), transformation, serving (SQL).
- **Book ideas**: FDE Ch1 evolution of the field (scale first, then quality and latency); FDE Ch3 plan for failure, scalability, loose coupling; FDE Ch7 snapshot vs differential extraction, schema evolution; FDE Ch6 small files, object vs HDFS storage; table formats [Modern].
- **Lessons**: solve schema ownership at ingestion; ingest raw once and derive many times; updates and late data are the hard part once scale is solved; incremental processing is what cuts latency and cost.
- **Practice question**: Map each Gen 1 component to a lifecycle stage, and explain why Gen 2 fixed scale but made freshness worse.

## C2. Public Health England loses 15,841 COVID-19 cases to a file format limit (Oct 2020)

- **Source**: iTnews, "File format fail behind England's COVID case underreporting", Oct 2020 — https://www.itnews.com.au/news/file-format-fail-behind-englands-covid-case-underreporting-554318 (read 2026-12-14). Also The Register, 2020-10-05.
- **What happened**: labs sent test results to PHE as CSV files. PHE loaded them into Excel templates using the old **.XLS** format (max 65,536 rows) to feed contact tracing and dashboards. Rows beyond the template's capacity (reported as about 1,400 cases per template) were silently dropped. **15,841 cases** between 25 September and 2 October 2020 went unreported, delaying contact tracing. Temporary fix: split files into smaller batches.
- **Lifecycle**: ingestion (file-based) and transformation; undercurrents: data management (quality: completeness), DataOps (no monitoring), architecture (a spreadsheet in a critical pipeline).
- **Book ideas**: FDE Ch7 practical issues with file formats and file-based ingestion; FDE Ch2 data quality and DataOps observability; FDE Ch11 "dark matter" spreadsheets; FDE Ch3 choose common components wisely.
- **Lessons**: reconcile row counts between every hop (input rows = loaded rows + rejected rows); fail loudly instead of truncating; don't let a desktop format be a production component; volume monitoring would have caught it the first day.
- **Practice question**: Design three automated checks that would have stopped the loss, and say at which lifecycle stage each runs.

## C3. Unity Software: bad ingested data hits its ad-targeting models, ~$110M impact (2022)

- **Source**: Unity Q1 2022 prepared remarks (investor relations, May 2022) — https://s205.q4cdn.com/200788659/files/doc_events/2022/05/Q1-2022-Prepared-Remarks.pdf (read 2026-12-14).
- **What happened**: Unity said a fault in its platform reduced the accuracy of its Audience Pinpointer ad-targeting tool, and that it lost value in part of its training data, partly from **ingesting bad data from a large customer**. It estimated the impact at **about $110 million** of 2022 revenue.
- **Lifecycle**: ingestion → transformation → serving to ML; undercurrents: data management (quality, lineage), DataOps (monitoring of input distributions).
- **Book ideas**: FDE Ch9 serving data for ML (trust, training data quality), FDE Ch2 data quality; [Modern] data contracts and distribution monitoring.
- **Lessons**: ML pipelines need input validation and drift checks, not only model metrics; quarantine suspicious upstream data before it reaches training sets; keep lineage so you can find and remove bad training data and retrain.
- **Practice question**: Which observability signal (freshness, volume, schema, distribution, lineage) would most likely have caught this first, and how would you contain it once found?

## C4. GitLab.com database outage: deleted primary, five backup methods failed (Jan 2017)

- **Source**: GitLab, "Postmortem of database outage of January 31", 2017-02-10 — https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/ (read 2026-12-14).
- **What happened**: while fixing replication under load, an engineer ran a delete of the data directory on the **primary** instead of the secondary; about 300 GB was removed. Recovery options failed: pg_dump backups to S3 were empty because the job used a PostgreSQL 9.2 client against a 9.6 database and failure emails were silently rejected; disk snapshots were not enabled for the DB servers; replication was broken; WAL archiving wasn't used. They restored from a ~6-hour-old staging LVM snapshot; about six hours of database data (projects, issues, comments, users) was lost and the site was down ~18 hours. Fixes included hourly snapshots, automated backup-restore testing, point-in-time recovery, backup monitoring and a named owner for data durability.
- **Lifecycle**: storage; undercurrents: security/ops (backups), DataOps (monitoring, runbooks), architecture (plan for failure).
- **Book ideas**: FDE Ch10 "always back up your data"; FDE Ch3 principle 2 plan for failure (RTO/RPO); FDE Ch2 DataOps incident response.
- **Lessons**: a backup you haven't restored is not a backup; monitor that backups exist and are non-empty; make destructive commands hard to run on the wrong host; one owner per durability concern.
- **Practice question**: Write RTO and RPO targets for this database and a weekly test that proves you meet them.

## C5. Airbnb Minerva: one definition per metric (2021)

- **Source**: Airbnb Engineering, "How Airbnb Achieved Metric Consistency at Scale" (part 1 of the Minerva series) — https://medium.com/airbnb-engineering/how-airbnb-achieved-metric-consistency-at-scale-f23cc53dea70 (read 2026-12-14).
- **What happened**: different teams gave leaders different answers to the same business question because they used slightly different tables, definitions and logic, and nobody could tell which was right; trust in data fell. Airbnb built **Minerva**, a metric platform used as the single source of truth for analytics, reporting and experimentation, with the goal "define metrics once, use them everywhere".
- **Lifecycle**: transformation and serving; undercurrents: data management (definitions, governance).
- **Book ideas**: DWT Ch3 conformed facts and dimensions (same name must mean the same definition); DWT Ch15 mistake 1; FDE Ch9 data definitions and logic, semantic/metrics layers, trust.
- **Lessons**: metric drift is a modeling and governance problem, not a dashboard problem; conform definitions centrally and compile them to every tool.
- **Practice question**: Two dashboards show different "active users" for last month. List the possible causes by lifecycle stage and the order you'd check them.

## C6. Netflix creates Apache Iceberg to replace Hive-style tables

- **Source**: Apache Iceberg incubator proposal — https://cwiki.apache.org/confluence/display/INCUBATOR/IcebergProposal (read 2026-12-14).
- **What happened**: Iceberg was first developed at Netflix as a new table layout improving on Hive tables: atomic changes, snapshot isolation for reads, safe schema evolution, column projection, predicate pushdown with file-level statistics, and correct behavior on cloud object stores with weak guarantees (eventual consistency, slow listing, no renames). It became an Apache project.
- **Lifecycle**: storage (abstraction layer); serves transformation and serving engines.
- **Book ideas**: FDE Ch3/Ch6 data lake → next-generation lake / lakehouse; FDE Ch6 object storage properties and consistency; FDE Ch4 interoperability and open source.
- **Lessons**: first-gen lakes failed on table semantics, not on storage cost; an open table format lets many engines share one copy of data safely.
- **Practice question**: Explain which Gen 2 problems at Uber (C1) a table format solves and which it doesn't.

---

## Template for new cases

```
## C<n>. <Company/incident> (<year>)

- **Source**: <publisher, title, date> — <URL> (read YYYY-MM-DD).
- **What happened**: <facts from the source only, with numbers>
- **Lifecycle**: <stages + undercurrents>
- **Book ideas**: <FDE Ch / DWT Ch references>
- **Lessons**: <our analysis, labelled as such>
- **Practice question**: <one question that tests the idea>
```

Rules: primary or reputable sources only; no copied paragraphs; mark anything not in the source as analysis; keep each case under ~25 lines.
