---
name: data-engineering
description: Design, review and teach data engineering work using the data engineering lifecycle (Reis & Housley, Fundamentals of Data Engineering) and Kimball dimensional modeling (Kimball & Ross, The Data Warehouse Toolkit), updated with current practice (cloud warehouses, lakehouse table formats Iceberg/Delta/Hudi, ELT with dbt, snapshots, data tests and contracts, Airflow/Dagster, Kafka/Flink streaming, observability, FinOps). Use when the user designs or reviews a data pipeline or data platform (数据管道、数仓、数据湖、湖仓), picks batch vs streaming, ETL vs ELT, warehouse vs lakehouse, full vs incremental, CDC, build vs buy; designs a star schema / fact table / dimension (事实表、维度表、粒度 grain、SCD 缓慢变化维、代理键 surrogate key、总线矩阵 bus matrix、一致性维度); writes or reviews dbt models, snapshots, data quality tests or data contracts; analyzes a real data incident or company architecture case; or studies/teaches these two books (学数据工程、出案例题、批改). Not for pure ML modeling, BI chart design or general SQL syntax help.
---

# 数据工程：生命周期 + 维度建模 + 现代做法

目标：用两本书的框架做出能落地的设计和评审，书过时的地方用现代做法补上，并说清楚哪句来自哪里。

## 来源与标注约定（先读）

- **FDE**：Joe Reis & Matt Housley, *Fundamentals of Data Engineering*, O'Reilly, 2022。主线：生命周期 5 阶段 + 6 条 undercurrents、架构原则、选技术。
- **DWT**：Ralph Kimball & Margy Ross, *The Data Warehouse Toolkit*, 2nd ed., Wiley, 2002。主线：四步维度设计、grain、事实表类型、SCD、一致性维度与总线矩阵、行业案例。
- 引用写成「FDE Ch3」「DWT Ch4」。全部是自己的话转述，不抄原文，不复制图表。
- **[Modern]**：书里没有或已过时、按 2026 年现行官方文档补充的做法，附链接。工具细节变化快，用之前再查一次官方文档。
- **[Inference]**：为了能执行而补的判断顺序或取舍，书里没有逐条规定。
- DWT 是 2002 年版：没有云数仓、dbt、列存的廉价宽表、开放表格式。凡涉及这些，以 [Modern] 为准，并说明差别。
- 真实案例只写来源里有的事实；分析结论标成分析。

## 1. 核心框架（FDE Ch1–2）

**生命周期 5 阶段**：Generation（源系统）→ Storage → Ingestion → Transformation → Serving。Storage 贯穿全程。

**6 条 undercurrents**，每个设计都要过一遍：Security、Data management（治理、目录、血缘、质量、隐私）、DataOps（自动化、可观测、事故响应）、Data architecture、Orchestration、Software engineering。

任何问题先定位：它在哪个阶段？碰到哪几条 undercurrents？再往下选技术。详见 `references/lifecycle.md`。

## 2. 设计一个数据系统的步骤 [Inference，按 FDE 组织]

1. **从使用者倒推**：谁用、做什么决定、能接受多旧的数据（freshness SLA）、要多快（latency）、错了代价多大（FDE Ch9 trust）。
2. **摸清源系统**：类型（OLTP/API/日志/事件/文件/SaaS）、数据量和速度、谁负责、schema 会不会变、变了谁通知（FDE Ch5）。能签 data contract 就签 [Modern]。
3. **定架构**：warehouse / lake / lakehouse，batch / streaming，按九条原则检查（FDE Ch3）。用 `references/checklists.md` §1–2。
4. **选技术**：团队能力、上线速度、互通性、TCO/TOCO、immutable vs transitory、build vs buy、serverless vs servers（FDE Ch4）。优先可逆的决定。每个阶段和 undercurrent 该用哪类工具、什么时候选哪个，见 `references/tooling-by-stage.md` [Modern]。
5. **设计摄入**：全量 / 增量 / CDC，幂等，去重键，迟到数据规则，dead-letter，schema 演进（FDE Ch7）。
6. **设计存储**：格式（Parquet + 表格式）、分区与聚簇、保留期、成本估算（FDE Ch6）。
7. **建模与转换**：分层（staging → intermediate → marts），分析层用维度模型（DWT 四步，见第 3 节），dbt 落地 [Modern]（FDE Ch8）。
8. **服务**：指标只定义一次（semantic layer），权限，给 BI/ML/reverse ETL 的接口（FDE Ch9）。
9. **上线前评审**：`references/checklists.md` §11 管道评审清单；质量测试见 `references/quality-ops-security.md`。

小问题不用走全流程：只回答被问到的那一步，但点出它碰到的 undercurrent。

## 3. 维度建模速用（DWT Ch2–5, Ch15）

1. **选业务过程**（一个度量事件，不是部门，不是报表）。
2. **声明 grain**：写成「one row per …」，优先最原子粒度。
3. **选维度**：每个维度在该粒度下只有一个值。
4. **定事实**：该粒度下的数值，标明 additive / semi-additive / non-additive。

再决定：事实表类型（transaction / periodic snapshot / accumulating snapshot / factless）、每个属性的 SCD 类型、代理键、一致性维度、总线矩阵。细节和十大错误见 `references/dimensional-modeling.md`。

**现代取舍** [Modern]：星型模型（带 SCD 历史和一致性维度）做受治理的核心层；给具体使用者再在上面做宽表（OBT）或 semantic layer。type 2 用 dbt snapshots 或 MERGE 实现。

## 4. 决策速查

| 问题 | 去看 |
|---|---|
| batch 还是 streaming | checklists §1 |
| warehouse / lake / lakehouse | checklists §2，architecture.md |
| grain 怎么定 | checklists §3 |
| 哪种事实表 | checklists §4 |
| 哪种 SCD | checklists §5 |
| 星型 / OBT / Data Vault | checklists §6 |
| ETL / ELT，全量 / 增量，快照 / CDC | checklists §7–9 |
| build vs buy | checklists §10 |
| 质量测试、data contract、可观测、编排、安全、成本 | quality-ops-security.md |
| 名词 | glossary.md |

## 5. 常见坑（两本书合并）

- 先挑工具再想需求（FDE Ch4）；照搬大厂架构（FDE Ch4 cargo-cult）。
- 没声明 grain，或在明细事实表里塞汇总值导致重复计算（DWT Ch15）。
- 用业务主键 / 智能键关联事实和维度（DWT Ch15）。
- 所有属性都用 type 1，历史丢了（DWT Ch15）。
- 同名指标不同口径（DWT Ch3 conformed facts；Airbnb Minerva 案例）。
- 摄入不幂等，重跑就重复；没有迟到数据规则（FDE Ch7）。
- 只看任务成功、不看数据：没有行数核对、新鲜度、分布监控（FDE Ch2；PHE 案例）。
- 备份从没恢复演练过（FDE Ch10；GitLab 案例）。
- 用 streaming 做一天看一次的报表；成本没人负责（FDE Ch3 FinOps）。
- 关联时 fan-out 放大金额（FDE Ch8）。

## 6. 工具（scripts/，只用 Python 标准库）

- `scripts/dimcheck.py MODEL.json`：检查维度模型规格（grain、事实表类型、可加性、代理键、SCD 决定、文本放事实表、混合粒度、未知维度），并输出总线矩阵。示例：`scripts/examples/retail_model.json`（正确）、`bad_model.json`（故意出错）。有 ERROR 时退出码 1，可放进 CI。
- `scripts/scd2.py --dim … --staging … --nk … --type2 … --type1 … --load-date YYYY-MM-DD`：生成 SCD type 1/2 混合更新 SQL（先 type 1 覆盖，再关闭变更行，再插新行；重跑不变；`--deletes invalidate` 处理全量快照里消失的键）。`--dialect sqlite` 可本地测试；云数仓里一般用 dbt snapshots 或 MERGE。
- `tests/run_lab.py`：在 SQLite 里搭一个玩具零售星型模型，跑三天变更和质量检查。改脚本后先跑它，全过才提交。
- **按阶段选工具**：`references/tooling-by-stage.md` 按生命周期每个阶段（Generation、Ingestion 含 CDC、Storage 含表格式、Transformation 的 batch 和 streaming、Serving）和每条 undercurrent（编排、数据质量、目录与血缘、安全、IaC/CI-CD、成本）列出工具类别、开源和托管选项、什么时候选哪个、许可证变化，并按 FDE Ch4 的选型问题来判断。
- **免费本地练手**：`labs/local-stack/` 是一条能跑的完整管道：Postgres → dlt → DuckDB → dbt（含数据测试和 unit test）→ Dagster → CSV 给 Tableau。步骤在它的 README，2026-12-14 实测通过。

## 7. 案例与教学模式

- 真实案例库在 `references/cases.md`（Uber 数据平台演进、PHE Excel 行数上限、Unity 坏数据、GitLab 备份、Airbnb Minerva、Netflix Iceberg），每个都有来源、生命周期定位、对应章节和一道练习题。
- 用来教学时：一次一小节，先一句结论，再 3–6 个要点各配例子；之后用一个真实案例出题（附来源），学习者答完、批改（给分、对在哪、漏了什么、标准要点）后再进下一节；一章结束出综合案例（满分 100）。语言跟随学习者。
- 批改时对照本 skill 的框架，指出答案对应的阶段和 undercurrent。

## 8. 怎么扩展这个 skill

- **新案例**：按 `references/cases.md` 末尾模板追加，编号顺延；必须有可打开的一手或可靠来源和阅读日期。
- **教学或对话里发现的新要点**：写进对应的 reference 文件（不要另开零散文件），标明来源（书的章节、[Modern] 链接或 [Inference]）。
- **工具改动**：同时改 `tests/run_lab.py`，跑通后再提交。
- 每次改动在仓库根目录 `CHANGELOG.md` 记一行，必要时更新 `index.json` 的 `updated`。
- 不抄书原文；书的观点和现代做法冲突时，两个都写，说明为什么现在这么做。
