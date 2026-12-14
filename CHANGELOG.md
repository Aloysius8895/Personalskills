# Changelog

## 2026-12-14

- `market-analyst-reflection`: added section 6 行动反思 (each recommended buy/sell/hold action is scored against its alternative on a notional position and graded 好/一般/差, with root cause and improvement, plus a running action scorecard), checklist item 8 (every view carries an action, a concrete position size, a reference price and a change-of-mind trigger), and section 7 on helper scripts. Rules 1–38 and their numbers are unchanged.
- Added `market-analyst-reflection/scripts/` (`indicators.py`, `action_score.py`, `drive_name.py`, README) and `tests/test_scripts.py` (10 offline tests, all pass). Not tested on live data: Yahoo Finance is blocked from the environment where the scripts were written; the failure path was checked and reports 拿不到 with no numbers.
- Added `skills/data-engineering/references/tooling-by-stage.md` at the owner's request: tool categories and common options for each lifecycle stage and undercurrent, when to pick which (tied to FDE Ch4), quick picks by situation and a licence watch (Terraform BUSL, Soda Core ELv2, dbt v2 `dbt`/`dbt-oss`, OpenMetadata). Versions and licences checked on official docs and PyPI on 2026-12-14.
- Added `skills/data-engineering/labs/local-stack/`: a free local pipeline (Postgres → dlt → DuckDB → dbt with data tests and a unit test → Dagster → CSV export). Tested end to end on 2026-12-14 with two runs (incremental merge kept 4 rows, dbt PASS=10). Not tested: the Docker command for Postgres, Airbyte, Airflow, Metabase, DataHub.
- Added `skills/data-engineering` at the owner's request: a data engineering skill built from *Fundamentals of Data Engineering* (Reis & Housley, 2022) and *The Data Warehouse Toolkit*, 2nd ed. (Kimball & Ross, 2002), with current practice added and marked [Modern] (cloud warehouses, Iceberg/Delta/Hudi, dbt snapshots/tests/contracts, ODCS data contracts, Airflow assets, Kafka delivery semantics, Flink watermarks, FinOps), each with an official-doc link. Chinese `SKILL.md`; English `references/` (lifecycle, architecture, ingestion-storage, modeling-transformation-serving, dimensional-modeling, quality-ops-security, checklists, cases, glossary). All book content paraphrased with chapter citations.
- Added two stdlib-only tools: `scripts/dimcheck.py` (lints a dimensional model spec and prints the bus matrix) and `scripts/scd2.py` (generates SCD type 1/2 SQL).
- Added 6 verified cases to `references/cases.md`: Uber big data platform Gen1–4, Public Health England XLS row limit (15,841 cases), Unity bad ingested data (~$110M), GitLab 2017 backup failure, Airbnb Minerva, Netflix/Apache Iceberg. New cases and lesson findings are appended there.
- Tested with `tests/run_lab.py` on a toy SQLite retail star schema (28/28 checks). Not tested: real cloud warehouses, dbt, orchestrators and streaming engines (need accounts or paid services).

## 2026-12-12

- Added `market-analyst-reflection/SKILL.md` (top-level folder, at the owner's request): the market analyst's pre-forecast checklist, post-close reflection process and 38 accumulated improvement rules, moved unchanged from the old reflection log. Scheduled pre-market and recap runs read it from the raw URL. Not tested as a lab task: it is a working rulebook, used by live runs from 2026-12-12.

## 2026-11-28

- Removed `skills/agent-code-verification-and-maintenance` at the owner's request. Its two parts now live in `skills/agent-test-backfill-pipeline` (video `D_4Rn6uLdQM`) and `skills/agent-prose-system-upkeep` (video `oeknLUsN_GE`).

## 2026-11-20 (split of agent-code-verification-and-maintenance)

- Added `skills/agent-test-backfill-pipeline` from the talk *225,000 Lines of Tests, Written and Merged by Agents* by Kush Agrawal, Duolingo (AI Engineer, video `D_4Rn6uLdQM`). It is the test-backfill part of `agent-code-verification-and-maintenance`, split out and rebuilt with Claude skill-creator, reviewed with writing-for-agents.
- Added `skills/agent-prose-system-upkeep` from the talk *Agents Made Code Free. Maintaining It Didn't Get Cheaper.* by Dmitry Buykin (AI Engineer, video `oeknLUsN_GE`). It is the long-term maintenance part of `agent-code-verification-and-maintenance`, split out and rebuilt the same way.
- `agent-code-verification-and-maintenance` is kept for now; whether to remove it is still open.
- Tested `agent-test-backfill-pipeline` on a tiny untested Python shop in a local git repo (64/64 checks). The first trial batch failed the inner-loop gate (2 of 5 files reviewable); after a lint and a codebase change, the second batch was 6/6 green. The selector's three filters, idempotent parallel children, the table-driven PR state machine (stale, conflict, fix cap of 5 with a 30-day cooldown, script-only format fixes), git-blame reviewer routing with a cap, judge rejections for J1-J8, the human-approval merge gate and the label trigger all behaved as described. Slice coverage went from 0.82% to 15.05% (view-model layer 10.91% to 96.36%, UI layer still 0). A mutation spot-check killed 4 of 5 mutants. Found one wording issue: read literally, row 5 of the action table ("already has a reviewer -> skip") hides row 8 ("reviewer rejected -> close").
- Tested `agent-prose-system-upkeep` on a tiny four-slice refund/amend prose system with 48 frozen sessions (47/47 checks): slice guard and human-only merges, prose lint, minimal context and handles, row-or-NO_MATCH decisions, a code-only write path with an idempotent journal, signal triage with a sibling-slice search, walk solidifying, replay blast radius, dropped-branch detection, anti-overfitting strip, batch-tail check, evidence-backed deletion, ratchet and file memory.
- Not tested (accounts or paid services needed): real Git platform settings, hosted orchestration and storage, real LLM agents/judges/review bots, dashboards, and the speaker's unpublished prose compiler.

## 2026-11-20

- Replaced `skills/agent-proof-codebase` with `skills/agent-environment-design`, a rebuild of the same talk (*All Code Is Slop (Except Mine)*, Lauren Tan, video `O_zcc6Xl12g`) made with Claude skill-creator and reviewed with writing-for-agents. The old `agent-proof-codebase` directory is removed. The new skill points to the separate upstream skill `agent-proof-codebase` at https://github.com/cassandre60/skills for gate building, and keeping a different skill with the same name here would clash with that.
- Tested the new skill on a tiny Electron-style JS project: a root-cause lint caught 5 timer patches, cross-boundary imports, and justification comments; cleanup made it pass; a new counterexample was blocked; a runtime test passed without timers.

## 2026-11-19

- Added `skills/agent-proof-codebase` from the talk *All Code Is Slop (Except Mine)* by Lauren Tan (AI Engineer, video `O_zcc6Xl12g`).
- Tested the skill on a tiny Python task-list helper: a custom AST lint failed on bare `except:` and passed after the root-cause fix.
- Added `skills/agent-unit-test-backfill-pipeline` from the talk *225,000 Lines of Tests, Written and Merged by Agents* by Kush Agrawal, Duolingo (AI Engineer, video `D_4Rn6uLdQM`). Kept as a separate skill from `agent-proof-codebase`: this one is a test-backfill pipeline (selector, quality gates, PR state machine), not general agent-environment guardrails.
- Tested the skill on a tiny untested Python shop (pricing / inventory / order repository). A selector picked the slice files; quality gates closed or rejected shortcut PRs; good tests raised slice coverage from 0% to 100%; a PR state machine took the expected action on eight fixture PRs.
- Replaced `skills/agent-unit-test-backfill-pipeline` with `skills/agent-code-verification-and-maintenance`, merging the Duolingo talk (`D_4Rn6uLdQM`) and the Maersk/Dmitry Buykin talk (`oeknLUsN_GE`) into one skill as requested. The old skill name is retired; its directory should be deleted from the repo.
- Kept it separate from `agent-proof-codebase`: that skill is about general agent-environment guardrails, while this one covers a test-backfill pipeline plus long-term maintenance (slices, prose-as-code, weekly cleanup).
- Re-ran the earlier shop-repo pipeline test for Part A (still passing). Tested Part B on a tiny two-slice order-amendment system: slice guards, prose mutation checks, limit drift, write-path journal, blast-radius replay, dropped-branch detection, and a ratchet cleanup all behaved as the skill describes.
