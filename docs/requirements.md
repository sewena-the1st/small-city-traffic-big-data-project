# Smart City Traffic Data Platform requirements

| Version | Date | Repository | Status |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | smart-city-data-platform | PLANNED |

Source authority is `final-project-task-specification.pdf`, §§3–10, pp. 2–10. `BIG DATA PROJECT.docx` supplies the proposed phase sequence and stack. Acceptance criterion identifiers (AC), task identifiers (T) and deliverable identifiers (D) follow the specification. Commands and artifact paths are PROPOSED interfaces for later phases. The proposed `scripts/assess.py` dispatcher will use frozen configurations and run identifiers. All tests below are plans.

## Task and acceptance matrix

| Task ID | Professor requirement and acceptance criterion | Implementation components and planned command | Input and output artifacts | Positive tests | Negative or failure tests | Minimum acceptance evidence | Evidence path | Deliverables | Dependencies | Status | Unresolved decisions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T01 | Source profiling and multi-pattern ingestion (AC01) | Source catalogue, file adapter and independent application programming interface (API) adapter. `python scripts/assess.py AC01` | Source files and weather request → `configs/sources.yaml`, original Bronze bytes and acquisition manifests | Re-ingest prescribed sources, compare content hashes and trace both runs, verify at least two independent real source types plus image metadata | Missing files, timeout, truncated or corrupt response, invalid request parameters | Configurations, logs, source inventory with origin, licence, address, fields, format, range and refresh, row and file counts, schemas, anomalies, provenance and hashes | `evidence/AC01/` | D01, D03, D05, D07 | T02 for committed Bronze proof | PLANNED | U04, U09, U10, U12 |
| T02 | Distributed storage and layered data layout (AC02) | Hadoop Distributed File System (HDFS) or approved equivalent, access controls and layer registry. `python scripts/assess.py AC02` | Storage configuration and sample artifact → Bronze/Silver/Gold paths, storage catalogue, statistics and read/write results | Write, inspect placement, read and compare hashes, demonstrate Spark reads and writes | Lose and restore one DataNode or equivalent approved fault, verify expected readability and recovery | Layered paths, configuration, access rules, replication/durability rationale, file/object statistics, Spark read/write proof | `evidence/AC02/` | D02, D04, D05, D07 | T08 environment prerequisites | PLANNED | U01, U02, U06, U12 |
| T03 | Distributed Spark batch processing (AC03) | PySpark, Spark Structured Query Language (SQL), Parquet transforms. `python scripts/assess.py AC03` | Bronze and quality configuration → Silver and Gold, physical plan, samples and reconciliation | Normalise types, timestamps and units, apply valid joins where defensible, deduplicate and aggregate. Rerun pinned inputs. Show a distributed shuffle or partitioned aggregation and meet functional and large-scale gates | Bad schema, duplicate keys, ambiguous timestamps, failed writes or mismatched counts stop or route as designed | Repeatable jobs, input/output reconciliation, before/after samples, job and stage logs and distributed aggregation plan | `evidence/AC03/` | D02, D03, D07, D09 | T01, T02, T05 rules | PLANNED | U06, U09, U10 |
| T04 | Kafka/Flink event-time streaming (AC04) | Versioned replay producer/topic, Flink windows, exception outputs and checkpoints. `python scripts/assess.py AC04` | Gold hourly records, replay configuration and isolated fixtures → topic/offset logs, windows, exceptions and restart evidence | Produce and consume at least 10,000 event-time records with original times, verify out-of-order event-time aggregation and bounded replay completion | Duplicate, malformed and late events, failed process and checkpoint restart with sink reconciliation | Produce/consume counts and logs, window expectations and outputs, watermark and result update policy, exception tests, checkpoint recovery and defensible delivery scope | `evidence/AC04/` | D02, D03, D04, D07, D10 | T02, T03, T05 | PLANNED | U06, U09, U10, U11, P07 |
| T05 | Data quality and governance (AC05) | Versioned schema, quality rules, disposition router, reports and lineage. `python scripts/assess.py AC05` | Bronze, rules and isolated fixtures → accepted Silver, quarantine, rejected and reports | Demonstrate valid control and deterministic reconciliation. Exercise at least six rules for schema/type, required values, key presence, uniqueness, numeric range, timestamps or source completeness | Reproduce at least five anomaly categories using isolated fixtures. Proposed cases cover missing value, duplicate, invalid type, out-of-range number, and malformed or abnormal timestamp. Test incomplete source separately | Executable rules and fixture definitions, valid control, accepted/quarantined/rejected counts and reason samples, quality report, field meanings, version and raw-to-published lineage | `evidence/AC05/` | D02, D03, D05, D06, D07 | T01, T02 for routing, T07 for full trace proof | PLANNED | U04, U10 |
| T06 | Analytics queries and performance evaluation (AC06) | Spark SQL queries and fixed workload harness. `python scripts/assess.py AC06` | Pinned product and trip-data snapshots → query outputs, execution plans and measurements | Hourly patterns, working day versus holiday, traffic by documented weather class. Compare comma-separated values (CSV) versus Parquet and partitioned versus unpartitioned Parquet with at least three paired repetitions per experiment | Detect unequal snapshots, query logic, counts/answers or cache/warm-up conditions and invalidate the comparison | Fixed logic, date range, data volume, environment, resources, plans, cache and warm-up policy, recorded elapsed times and conclusions derived from execution | `evidence/AC06/` | D03, D07, D08, D09, D10 | T03 and T07 for published analytics inputs | PLANNED | U06, U09 |
| T07 | AI-ready versioned data products (AC07) | Artificial intelligence (AI) consumer contracts, release publisher and independent reader. `python scripts/assess.py AC07` | Gold hourly/features candidates, image manifest, Flink windows and quality evidence → four versioned release products and manifests | Read all four independently using only documented instructions. Check type, key, size/count, time semantics, provenance and authorised image metadata access | Reject invalid schema, unreadable paths, leakage across temporal cutoffs, missing restricted-file access or failed quality gate, verify a failed candidate remains unpublished | Four contracts, version descriptions, manifests with lineage, validation and quality summary, read-back logs, access instructions and known limitations | `evidence/AC07/` | D02, D05, D06, D07, D09, D10 | T02–T05, image access and optional R0 handoff coordination | PLANNED | U03, U04, U10, U12 |
| T08 | Deployment, integration and reproducibility (AC08) | Course baseline or Docker Compose, version pinning, runbook and recovery harness. `python scripts/assess.py AC08` | Fresh environment, configuration and safe secret references → run/recovery logs and published outputs | Follow instructions in a fresh environment from acquisition to publication, then rerun against pinned inputs | Recover one chosen failure such as Flink worker restart and verify outputs. Check safe configuration and redaction | Dependency versions, config, execution order, logs, rerun/recovery evidence and secret handling | `evidence/AC08/` | D01, D04, D07, D09, D10 | Environment bootstrap before T02, integrated validation after T01–T05 and T07 | PLANNED | U01, U02, U06, U11 |
| T09 | Data visualisation and demonstration (AC09) | Notebook, Streamlit or equivalent and demo runbook. `python scripts/assess.py AC09` | Verified products, quality and benchmark exports → traced analysis surface and demo | Show source coverage, processing volume, quality metrics, batch results, stream windows and a performance comparison. Demonstrate one end-to-end pipeline and an abnormal case | Fail clearly on missing, stale or mismatched release inputs and verify chart lineage | Notebook or dashboard, source/release lineage, demonstration execution and exception evidence | `evidence/AC09/` | D03, D07, D09, D10 | T01–T08 evidence and products | PLANNED | U07, U08, U10, P05 |

## Shared acceptance gates

- Functional test ≥10,000 records. Large-scale batch test ≥1,000,000 distinct source business records. Event replay test ≥10,000 event-time records. Repeated copies do not qualify. Instructor approval is required before substituting equivalent data or adjusted criteria due to availability, licensing or teaching hardware.
- Use at least one reusable access mechanism, planned as Spark SQL and documented controlled reads. The four named products and their minimum contents are in the [architecture](architecture.md). The course supplies or jointly approves baseline R0. R1 is the verified student-produced release used for integration.
- Keep restricted data, credentials and private keys outside Git. Evidence must exclude secrets and personal data. Identify injected fixtures and separate them from real-source runs. Record real execution outcomes, including failures, and derive quality and performance measurements from run artifacts.
- Acknowledge datasets, third-party code, configuration templates and software with applicable licences. Disclose generative AI assistance and independently verify generated materials. Record genuine, auditable contributions where applicable.

## Grading

| Assessment component | Marks |
| --- | ---: |
| Source ingestion and provenance | 8 |
| Distributed storage and layout | 12 |
| Spark batch processing and performance | 18 |
| Kafka/Flink streaming | 15 |
| Quality and governance | 12 |
| AI-ready data products | 10 |
| Deployment and integration | 10 |
| Reproducibility and observability | 5 |
| Basic visualisation and demonstration | 5 |
| Reporting, documentation and compliance | 5 |
| Total | 100 |

The specification (p. 10) states the course weighting as data engineering 75, integration 15, and presentation/documentation 10.

## Submission deliverables

| ID | Deliverable | Planned documentation, code and tests | Evidence or completion check |
| --- | --- | --- | --- |
| D01 | README | `README.md`, prerequisites, configuration, start/run/recovery, hardware and auditable contributions if applicable | Fresh execution from `evidence/AC08/` |
| D02 | Architecture and system design | `docs/architecture.md`, `docs/decisions.md`, diagrams, responsibilities and tradeoffs | Trace design to storage, Spark, streaming and publication evidence |
| D03 | Source code | `src/`, `scripts/`, `tests/`, notebook or display assets, query and configuration files | Execution and negative cases in `evidence/AC01/` through `evidence/AC09/` |
| D04 | Reproducible environment | Course baseline declaration or `compose.yaml`, pinned dependencies, `.env.example`, safe config and runbook | Configuration and fresh run/restart in `evidence/AC02/` and `evidence/AC08/` |
| D05 | Data catalogue | `docs/data-catalogue.md`, `configs/sources.yaml`, acquisition steps, schema, storage and licence records | Source and storage inventory in `evidence/AC01/` and `evidence/AC02/` |
| D06 | Published products | `contracts/`, release manifests, access instructions and four controlled R1 releases with quality summaries | Independent read-back and lineage in `evidence/AC05/` and `evidence/AC07/` |
| D07 | Test evidence | `tests/`, logs, metrics, cases, and redacted verifiable screenshots where useful | Acceptance evidence from `evidence/AC01/` through `evidence/AC09/` |
| D08 | Performance report | `docs/performance.md`, fixed query workload, timing records, plans, charts and interpretation | Comparable recorded runs and plans in `evidence/AC06/` |
| D09 | Project report | `docs/project-report.md`, design, implementation, risks, limitations, conclusions and references | Trace claims to acceptance evidence and cite source and AI assistance |
| D10 | Runnable demonstration and presentation | `docs/demo.md`, runnable sequence and short presentation covering real ingestion through read-back and visualisation, plus one exception or recovery | Run records and verified display in `evidence/AC08/` and `evidence/AC09/` |

