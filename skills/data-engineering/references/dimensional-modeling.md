# Dimensional modeling (Kimball)

Source: Kimball & Ross, *The Data Warehouse Toolkit*, 2nd ed., 2002 (DWT). Paraphrased; chapter cited for each idea. The 2002 edition predates cloud warehouses and dbt; **[Modern]** notes say where practice has moved.

## Why dimensional (DWT Ch1)

- Goals of a warehouse: make information easy to find and understand, consistent, adaptable to change, fast, secure, and trusted enough to drive decisions. Business acceptance is the real test.
- Kimball's components: operational source systems → **staging area** (back room: extract, clean, conform; users don't query it) → **presentation area** (front room: dimensional models users query) → access tools.
- **Fact table**: numeric measurements of a business process at a declared grain. **Dimension table**: the descriptive context (who, what, where, when, why, how), wide, textual, and the main way users filter and group.
- Star schema = one fact table with foreign keys to its dimensions. Myths DWT Ch1 rejects: dimensional models are not only for summary data, not only for departments, not unscalable, not only for predictable queries, and not doomed to become unintegrated stovepipes (conformed dimensions fix that).

## Four-step design process (DWT Ch2)

1. **Select the business process** (a measurement event: an order, a shipment, a POS scan, a claim) — not a department, not a report.
2. **Declare the grain**: exactly what one fact row means, e.g., "one row per product per POS transaction line". Prefer the **most atomic** grain: it answers questions nobody has asked yet.
3. **Choose the dimensions** that are true to that grain (one value per fact row).
4. **Identify the facts**: numeric measurements true to that grain.

Grain comes before dimensions and facts. If a proposed dimension or fact doesn't match the grain, it belongs in a different fact table.

## Facts (DWT Ch1, Ch3, Ch5, Ch12)

**Additivity**
- *Additive*: summable across all dimensions (quantity, sales amount).
- *Semi-additive*: summable across some dimensions but not time (account balance, inventory level). Average or take period-end across time.
- *Non-additive*: never sum (unit price, ratios, percentages). Store numerator and denominator as additive facts; compute ratios at query time.

**Three fact table types** (DWT Ch5 comparison)
| Type | Grain | Row behaviour | Example |
|---|---|---|---|
| Transaction | one row per event | insert only | POS line, payment |
| Periodic snapshot | one row per entity per period | insert once per period | daily inventory, monthly account balance |
| Accumulating snapshot | one row per process instance with multiple milestones | row updated as milestones happen | order fulfilment, admissions pipeline, claims |

**Factless fact tables** (DWT Ch12): record events or coverage with no measures (student attendance, promotion coverage). Count rows. Coverage tables answer "what didn't happen" (products on promotion that didn't sell).

**Other fact techniques**: header vs line grain (allocate header-level facts like shipping cost down to lines, or keep a separate header fact; DWT Ch5); multiple currencies and units of measure (store standard + local, or conversion factors; Ch5); lag/duration facts in accumulating snapshots (Ch5); **conformed facts** — same name only if the same definition (Ch3).

## Dimensions (DWT Ch2, Ch5, Ch6, Ch9)

- **Date dimension** (Ch2): one row per day with calendar and fiscal attributes, holidays, weekday flags. Don't rely on SQL date functions alone; business calendars matter. Time of day is usually a separate dimension or a fact (Ch11).
- **Degenerate dimension** (Ch2, Ch5): an operational id (order number, invoice number) kept in the fact table with no dimension table.
- **Role-playing dimension** (Ch5): one physical dimension used in several roles (order date, ship date) through views/aliases.
- **Junk dimension** (Ch5): bundle low-cardinality flags and indicators into one small dimension instead of many tiny ones or fact columns.
- **Snowflaking** (Ch2): normalizing a dimension into sub-tables. Usually avoid it in the presentation layer: it complicates queries and saves little space. Hierarchies belong flattened in one dimension (Ch15 mistake 8).
- **Outriggers** (Ch6): a dimension referencing another, acceptable sparingly (e.g., a customer's first-purchase date).
- **Minidimensions** (Ch6, Ch9): split rapidly changing or banded attributes (age band, income band, score band) into their own small dimension to stop a huge dimension from exploding under type 2.
- **Multivalued dimensions and bridge tables** (Ch9, Ch13): when one fact row relates to many dimension rows (several diagnoses per bill, several account holders), use a bridge table with a weighting factor to avoid double counting.
- **Heterogeneous products** (Ch9, Ch15): core fact table with common facts plus custom fact tables per product type.
- **Audit dimension** (Ch8): describes how the row was loaded (batch, source, quality flags). **[Modern]** most teams add load metadata columns or a lineage tool instead.
- **Unknown/not-applicable rows**: give dimensions a special row (e.g., key −1 or 0) so facts never hold null foreign keys.

## Surrogate keys (DWT Ch2)

Use meaningless integer keys assigned in the warehouse, not the operational key. Reasons: insulate from source key changes and reuse, merge multiple sources, support type 2 history, handle "unknown"/"not yet happened", smaller joins. The natural key stays as an attribute. **[Modern]** many dbt projects generate a hash of the natural key (plus valid_from for type 2) instead of a sequence; this is deterministic across rebuilds but larger. Either is fine if consistent.

## Slowly changing dimensions (DWT Ch4)

| Type | What happens on change | Use when |
|---|---|---|
| **Type 1** | Overwrite the attribute; no history | Corrections, attributes where history doesn't matter |
| **Type 2** | Add a new row with a new surrogate key; old row keeps old value; track effective dates and a current flag | You must report facts by the value that was true *then* (sales by the region the customer was in at the time) |
| **Type 3** | Add a "previous value" column | A one-time reorganisation where users want both old and new views side by side |
| **Hybrids** (Ch4) | Combine, e.g., type 2 row plus a type 1 "current value" column on all rows | Need both "as was" and "as is" reporting |

Ch4 also covers predictable changes with multiple version overlays (several "as of year" columns) and rapidly changing attributes (move them to a minidimension). **[Modern]** later Kimball Group material names more types (0 = never change, 4 = minidimension, 6 = 1+2+3, 7 = dual keys); the logic is the same as the hybrids above.

**Type 2 mechanics**: on change, close the current row (valid_to = change date, is_current = false) and insert a new row (valid_from = change date, valid_to = far future, is_current = true). Fact loads look up the surrogate key **at the event date** (point-in-time join). The first version should start early enough that old facts can find it. `scripts/scd2.py` generates this SQL and `tests/run_lab.py` proves it.

**[Modern] dbt snapshots** implement type 2 for you: `strategy: timestamp` (uses an `updated_at` column, preferred) or `check` (compares listed columns); meta columns `dbt_valid_from`, `dbt_valid_to`, `dbt_scd_id`, `dbt_updated_at`; `hard_deletes: ignore | invalidate | new_record`; `dbt_valid_to_current` to use a far-future date instead of null (v1.9+). Snapshots only see the state at run time, so changes between runs are lost — capture CDC if every change matters. Source: [dbt docs: snapshots](https://docs.getdbt.com/docs/build/snapshots).

**Late-arriving data** (DWT Ch13): late facts must find the dimension version valid at their event date (not the current one); late dimension rows may need an inferred placeholder row that you update later.

## Enterprise integration: bus architecture (DWT Ch3)

- **Conformed dimensions**: the same dimension (same keys, attribute names, values) shared by several fact tables, or a strict subset (e.g., a month-grain rollup of date). They let you "drill across" processes and compare numbers.
- **Bus matrix**: rows = business processes, columns = dimensions, X where a process uses a dimension. It's the planning tool for the whole warehouse: build one process at a time, conform as you go. `scripts/dimcheck.py` prints it from a model spec.
- **Value chain** (Ch3): processes in sequence (orders → shipments → inventory → invoices) share dimensions; model each as its own fact table.

## Common modeling mistakes (DWT Ch15), paraphrased

1. Not conforming facts and dimensions across fact tables (isolated stovepipes; "revenue" meaning two things).
2. Expecting users to query normalized atomic data instead of dimensional atomic data.
3. Designing the model around a specific report instead of the measurement process.
4. Not declaring the grain, or mixing grains (e.g., adding period totals to a transaction fact so sums double count).
5. Using operational or "smart" keys to join facts to dimensions.
6. Solving all performance problems with hardware instead of aggregates, indexing and design. **[Modern]** cloud elasticity makes "more compute" easy, but it shows up on the bill: same lesson, now as FinOps.
7. Ignoring attribute change tracking (only type 1), or delaying a minidimension for volatile attributes.
8. Splitting hierarchies into many snowflaked tables.
9. Cutting descriptive attributes to save space.
10. Putting descriptive text (comments, names) in the fact table.

DWT Ch16 adds project-level mistakes, paraphrased: not talking to business users directly; making a multi-source mart (e.g., customer profitability) the first deliverable instead of one source; letting scope creep in after requirements are set; not getting executive support from the start; trying to plan everything upfront instead of starting from a light bus matrix and iterating; expecting users to build their own analytic apps; training on the tool with dummy data instead of on real data content; keeping support staff far from the business; not treating source-system owners as partners.

## [Modern] star schema vs one big table (OBT)

- Columnar warehouses compress repeated values and scan only needed columns, so wide denormalized tables are cheaper than in 2002 and very fast for BI.
- Keep the star (facts + conformed dimensions, SCD history) as the **governed core**; build wide tables or semantic-layer views **on top** for specific consumers. You keep history and conformance while users get simple tables.
- Pick OBT alone only for small, single-purpose datasets with no history needs.

## Industry chapters as a case library (DWT Ch5–15)

Use them as templates: retail (Ch2), inventory snapshots (Ch3), procurement & SCD (Ch4), order management & accumulating snapshots (Ch5), CRM & large customer dimensions (Ch6), accounting & GL snapshots (Ch7), HR & time-stamped dimensions (Ch8), banking & minidimensions, multivalued dimensions, heterogeneous products (Ch9), telecom & design review (Ch10), airline segments vs trips (Ch11), university factless facts (Ch12), health care bridges & late-arriving data (Ch13), clickstream sessions (Ch14), insurance value chain & bus matrix (Ch15).
