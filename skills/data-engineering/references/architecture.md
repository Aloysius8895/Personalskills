# Architecture and choosing technologies

Sources: FDE Ch3 (architecture) and Ch4 (choosing technologies). Modern notes marked **[Modern]**.

## What "good" architecture means (FDE Ch3)

- **Data architecture** = the design of systems that support the evolving data needs of an organization, reached by flexible, reversible decisions after weighing trade-offs. It is a subset of enterprise architecture.
- Two sides: **operational** (what must happen: latency, SLAs, who uses what) and **technical** (how: ingest X TB/hour, which storage).
- **Good** = serves business needs, uses common well-understood building blocks, is flexible, and keeps evolving. **Bad** = tightly coupled, rigid, centralized for its own sake, or built for imaginary scale.

## Nine principles (FDE Ch3)

| # | Principle | What it means in practice |
|---|---|---|
| 1 | Choose common components wisely | Shared object storage, one orchestration tool, shared catalog. Common enough to reuse, flexible enough for each team. |
| 2 | Plan for failure | Define availability, reliability, **RTO** (max acceptable downtime) and **RPO** (max acceptable data loss). Test restores. |
| 3 | Architect for scalability | Scale up *and down* (elastic). Scaling to zero saves money. |
| 4 | Architecture is leadership | Architects mentor and guide choices; they don't dictate every tool. |
| 5 | Always be architecting | Architecture is never finished; keep a baseline, target and plan. |
| 6 | Build loosely coupled systems | Components talk through APIs/contracts; teams can change parts independently. |
| 7 | Make reversible decisions | Prefer "two-way doors"; the tool landscape changes fast. |
| 8 | Prioritize security | Zero-trust thinking, shared-responsibility model in cloud, engineers own security. |
| 9 | Embrace FinOps | Cost is an architecture property. Watch spend continuously; pay-as-you-go can surprise you both ways. |

## Major concepts (FDE Ch3)

- **Domains and services**: a domain is the real-world area you model (sales, inventory); a service is a set of functions for it.
- **Distributed systems**: horizontal scaling, leader/follower, redundancy; design for partial failure.
- **Coupling**: tiers (single-tier, multitier), monolith vs microservices. Avoid the **distributed monolith** (many services that must deploy together).
- **Tenancy**: single vs multitenant; noisy neighbours and data isolation.
- **Event-driven architecture**: producers emit events, consumers react; loose coupling, but harder debugging.
- **Brownfield vs greenfield**: most work is brownfield. Prefer gradual replacement (the "strangler" pattern) over big-bang rewrites.

## Architecture patterns

| Pattern | Idea | Use when | Watch out |
|---|---|---|---|
| **Data warehouse** (FDE Ch3; Kimball) | Central, structured, schema-on-write store for analytics; separates OLAP from OLTP | Clean BI, governed metrics | Rigid if modeled for one report; cost of loading everything |
| **Data lake** (FDE Ch3) | Store everything raw on cheap object storage, schema-on-read | ML, raw history, unknown future uses | First-gen lakes became "data swamps": no ACID, no updates, poor governance |
| **Lakehouse** (FDE Ch3, Ch6) | Lake storage + warehouse features (ACID, schema, updates) via a table format | Mixed BI + ML on one copy of data | Operational maturity of the table format and catalog |
| **Modern data stack** (FDE Ch3) | Cloud, modular, managed: connectors → cloud warehouse → dbt → BI | Small/medium teams, speed to market | Tool sprawl, vendor costs add up |
| **Lambda** (FDE Ch3) | Batch layer + speed layer + serving layer | Legacy designs | Two code paths for the same logic; hard to keep consistent |
| **Kappa** (FDE Ch3) | Everything is a stream; replay the log to reprocess | Stream-native shops | Storage and replay cost; not everything is naturally streaming |
| **Dataflow model** (FDE Ch3) | Batch is a special case of streaming (bounded vs unbounded); windows, triggers, watermarks | Unified batch + stream (Beam, Flink) | Needs care with event time |
| **IoT** (FDE Ch3) | Devices → gateways → ingestion → storage; edge processing | Sensors, devices | Unreliable connectivity, late data |
| **Data mesh** (FDE Ch3, Ch9) | Domain-owned data products, self-serve platform, federated governance | Large orgs where a central team is the bottleneck | Mostly an organizational change; needs platform maturity |

**[Modern]** Since 2022 the warehouse/lakehouse line keeps blurring: cloud warehouses can read open table formats (e.g., Iceberg) and lakehouse engines offer SQL warehousing. Decide by workload, team skills and governance, not by label. See checklists.md → "Warehouse vs lake vs lakehouse".

## Choosing technologies (FDE Ch4)

Architecture first (*what/why*), tools second (*how*). Criteria:

- **Team size and capabilities**: a small team should not run complex self-hosted stacks. Avoid "cargo-cult" copying of big tech.
- **Speed to market**: deliver value early; choose boring, proven tools.
- **Interoperability**: how well does it connect (standard formats, SQL, APIs, connectors)?
- **Cost**: **TCO** (direct + indirect costs; capex vs opex) and **TOCO** (total *opportunity* cost of ownership: what you give up by locking into a choice). **FinOps**: make cost visible and owned.
- **Immutable vs transitory technologies**: immutable = long-lived foundations (object storage, SQL, networking, Linux, columnar formats). Transitory = the tool of the year. Build on immutable ones; keep transitory ones swappable and re-evaluate them on a regular schedule.
- **Location**: on-prem, cloud, hybrid, multicloud. Cloud economics differ from on-prem: you rent flexibility; data egress can be expensive. **Repatriation** makes sense mainly at very large, stable scale.
- **Build vs buy**: build only where it gives a competitive advantage; otherwise buy or use open source. For OSS, check community health (activity, maintainers, roadmap) and whether there is a managed version. Beware proprietary walled gardens.
- **Monolith vs modular**: modular = swap parts, but more integration work. Monoliths are simpler to reason about. Avoid the distributed monolith.
- **Serverless vs servers**: serverless suits spiky, small, event-driven work; at constant high load, servers/containers can be cheaper. Model the cost at expected volume.
- **Benchmarks**: be skeptical. Common tricks: tiny datasets, unequal tuning, comparing cost at different scales, cherry-picked queries.

### [Modern] cost models to understand (check current pricing pages)
- Cloud warehouses charge for **compute** and **storage** separately. Example: BigQuery has on-demand pricing (pay per data scanned) and capacity pricing (slots), and storage that drops in price for tables not modified for 90 days ([BigQuery pricing](https://cloud.google.com/bigquery/pricing), read 2026-12-14). Snowflake bills virtual warehouse compute separately from storage ([Snowflake key concepts](https://docs.snowflake.com/en/user-guide/intro-key-concepts)).
- Practical levers: partition/cluster to prune scans, avoid `SELECT *` on wide tables, incremental models instead of full rebuilds, auto-suspend idle compute, set budgets and alerts, tag cost by team/pipeline.
