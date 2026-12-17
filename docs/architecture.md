# Smart City Traffic Data Platform architecture

| Version | Date | Repository | Status |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | smart-city-data-platform | PLANNED implementation |

The course specification, `final-project-task-specification.pdf` (pp. 1–10), governs assessment. `BIG DATA PROJECT.docx` provides the proposed stack and phase sequence. See [requirements](requirements.md) for acceptance criteria and [decisions](decisions.md) for approval and implementation dependencies. The diagrams, paths, schemas and walkthroughs below are PROPOSED unless described as course requirements.

## 1. Purpose and boundaries

The assessed prototype ingests heterogeneous traffic-related data, preserves provenance, validates records, runs distributed batch and event-time processing, and publishes reusable products for analytics, Machine Learning (ML), and Computer Vision (CV). Reproducibility and independently verifiable results are required. The scope excludes production high availability, model training, registration, business create/read/update/delete (CRUD) interfaces and a standalone frontend. Spark Structured Query Language (SQL) access and controlled product reads satisfy the reusable access requirement. A Representational State Transfer (REST) application programming interface (API) remains optional. All Kafka traffic represents historical replay.

## 2. Components and data flow

```mermaid
flowchart TD
    U["UCI traffic files"] --> I["File and API adapters"]
    W["Open-Meteo API"] --> I
    T["NYC TLC Parquet"] --> I
    K["KITTI images and labels"] --> I
    I --> B["Bronze snapshots and manifests"]
    B --> Q["Schema and quality routing"]
    Q -->|Accepted| S["Silver validated Parquet"]
    Q -->|Quarantined| X["Quarantine"]
    Q -->|Rejected| J["Rejected records"]
    S --> P["Spark batch"]
    S --> M["Image manifest builder"]
    P --> G["Gold Parquet"]
    G --> A["Spark SQL and benchmarks"]
    G --> H["Hourly traffic candidate"]
    H --> R["Kafka historical replay"]
    G --> C["Contracts and release manifests"]
    R --> F["Flink event-time windows"]
    F --> E["Streaming exceptions"]
    F --> V["Window metrics candidate"]
    V --> C
    M --> C
    C --> D["Independent read-back and R1 promotion"]
    D --> N["Notebook or Streamlit"]
    A --> N
```

Adapters stage original files and API responses, check completeness and content hashes, then commit an immutable Bronze snapshot and manifest. Quality rules assign one terminal disposition to each record. Accepted records move to Silver with explicit types, units and temporal semantics. Spark produces Gold aggregates and feature candidates. The image branch reads validated file metadata, checks authorised image and label availability, and prepares the controlled manifest. The hourly candidate provides deterministic replay input. Flink routes streaming exceptions and writes window candidates. Publication reconciles candidates, verifies their contracts and exposes a release manifest only after independent read-back. The display reads verified products and evidence-backed analytics exports.

## 3. Trust boundaries

```mermaid
flowchart LR
    A["External sources"] -->|HTTPS and source terms| B["Acquisition"]
    B -->|Hashed immutable snapshots| C["Private distributed storage"]
    C -->|Explicit schemas and access controls| D["Spark and Flink processing"]
    D -->|Contracts and quality reports| E["Versioned publication"]
    E -->|Controlled reads| F["Analysts and ML/CV consumers"]
```

- **External sources** own availability, upstream schemas and timestamps, and licence terms. Hypertext Transfer Protocol Secure (HTTPS) protects supported transfers.
- **Acquisition** checks response status, request parameters, expected files, completeness and hashes. Partial or corrupt snapshots stay outside committed Bronze.
- **Private storage** protects raw data, restricted images, checkpoint state and exception payloads. Credentials stay in controlled secret storage outside Git and published evidence. Restricted image bytes remain private and outside Git and public releases.
- **Processing** uses explicit schemas, allowed paths and controlled access. Output eligibility depends on quality, lineage and reconciliation.
- **Publication** exposes only contract-validated, independently readable versions in the verified student release (R1). The course-supplied or jointly approved baseline (R0) lets downstream courses start independently. Actual R0 availability and handoff format are UNKNOWN.
- **Consumers** use documented paths and interfaces. Product contracts carry coverage, access and limitations so internal tables can evolve independently.

## 4. Services and ownership

| Component | Ownership and responsibility | Main input | Main output | Failure evidence |
| --- | --- | --- | --- | --- |
| Source catalogue | Acquisition profiles sources, permission, coverage and schema | Official references and source profiles | `configs/sources.yaml` and catalogue | Missing or conflicting metadata |
| File ingestion | Acquisition stages files and hashes bytes | UCI, TLC and KITTI files | Bronze snapshot and manifest | File or transfer error, checksum mismatch |
| API ingestion | Acquisition validates request and response | Open-Meteo request | Bronze JavaScript Object Notation (JSON) response and request manifest | Timeout, invalid response, parameter mismatch |
| Distributed storage | Storage maintains Hadoop Distributed File System (HDFS) or approved equivalent | Raw and processed files | Layers, exceptions, checkpoints and access controls | Unavailable path, missing block replica or durability evidence |
| Quality | Owns schemas, rules and terminal dispositions | Bronze records and source manifests | Accepted, quarantined and rejected records, quality report | Rule violations or count mismatch |
| Spark batch | Owns distributed normalisation, deduplication and aggregation | Bronze and Silver records | Silver and Gold Parquet with execution plans | Schema, job or reconciliation failure |
| Kafka replay | Owns replay encoding and transport | Gold hourly candidate | Versioned replay topic | Delivery or offset failure |
| Flink stream | Owns event-time state and windows | Replay topic | Window metrics and exception outputs | Malformed, duplicate, late or restart case |
| Product publisher | Owns contracts and release promotion | Gold, image and Flink candidates | Four versioned products and release manifest | Contract or read-back failure |
| Analytics and benchmarking | Owns query outputs and controlled comparisons | Published data and equivalent benchmark inputs | SQL outputs, plans and benchmark records | Unequal inputs or timings without reproducible context |
| Visualisation | Presents verified outputs | Products and verified reports | Notebook or Streamlit views | Empty, stale or untraceable charts |
| Evidence runner | Collects redacted execution evidence | Logs, plans, counts and captures | `evidence/ACxx/` acceptance artifacts | Missing, unsafe or untraceable evidence |

Visualisation leaves transformations to the processing and analytics layers.

## 5. Storage layout

The following are logical distributed-storage paths. Repository references elsewhere are relative.

```text
/data/bronze/<source>/snapshot=<immutable_snapshot_id>/
/data/silver/<source>/year=<YYYY>/month=<MM>/
/data/gold/<product>/version=<product_version>/run_id=<run_id>/
/data/quarantine/<source>/run_id=<run_id>/
/data/rejected/<source>/run_id=<run_id>/
/data/products/<product>/R1/<run_id>/
/data/checkpoints/<job_name>/
```

- **Bronze** keeps original bytes and acquisition manifests with source, request or file reference, schema snapshot, retrieval time, version, counts, file size and Secure Hash Algorithm 256-bit (SHA-256) digest.
- **Silver** holds typed, standardised, accepted rows. Where dates apply, organise by the documented event calendar. For undated image metadata use snapshot scope. Each run manifest fixes the exact Silver files read and written, including when date partitions are shared.
- **Gold** holds analytical aggregates and feature-ready candidates. Run identifiers (run IDs) isolate attempts. Immutable snapshot identifiers pin inputs. Partition on actual predicates and compact small files before publication where justified.
- **Quarantine** holds interpretable records requiring review or exclusion. **Rejected** holds records that cannot be safely parsed or accepted. Preserve reason, rule, source path and run ID subject to access controls. Count each record once by terminal disposition even if multiple rules fire.
- **Products** expose immutable releases after contract and read-back checks. Stage candidates and publish a manifest or release pointer as the final commit. On HDFS use a verified same-filesystem atomic rename where applicable. For an approved object store use an equivalent conditional manifest commit and prove readers see only complete releases. Retries must verify an existing release identity or use a new run ID.
- **Checkpoints** retain controlled stream recovery state. Verify storage replication or equivalent distributed durability under the assessed topology. A same-host demonstration covers a service failure, with host-level resilience outside its scope.

## 6. Source strategy and volume gates

Source addresses are from the course specification (p. 3). Access, licence details, actual coverage and measured counts remain UNKNOWN pending source profiling.

| PROPOSED source | Role and semantics | Official reference |
| --- | --- | --- |
| University of California, Irvine (UCI) Metro Interstate Traffic Volume | Historical hourly road-counter volume. Preserve observation location, direction, units and source time interpretation. | [Dataset](https://archive.ics.uci.edu/dataset/492/metro+interstate+traffic+volume) |
| Open-Meteo Historical Weather API | Independent historical API capture. Preserve coordinates, interval, requested time zone and weather provenance, including reanalysis versus station observations. | [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) |
| New York City Taxi and Limousine Commission (NYC TLC) Trip Record Data | Separate large-scale trip-record workload. Interpret counts as taxi trip activity. | [Trip record data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) |
| KITTI road-scene benchmark | Image and label checks and a controlled manifest, conditional on licence and access. | [Object detection benchmark](https://www.cvlibs.net/datasets/kitti/eval_object.php) |

Join only where spatial, temporal and semantic keys are defensible. Establish geographic coverage, time alignment and join cardinality before joining UCI and Open-Meteo. Publish weather analysis separately if alignment remains unverified. Keep TLC workloads separate from road-counter traffic products and document their differing measures.

| Required test | Minimum |
| --- | ---: |
| Functional | 10,000 records |
| Large-scale batch | 1,000,000 distinct source business records |
| Event replay | 10,000 event-time records |

Duplicating source rows does not contribute to scale. If source access, licensing or hardware makes a threshold impractical, seek instructor approval before using an equivalent workload or adjusted criterion. Deliberately injected anomalies use isolated fixtures and separately labelled evidence.

## 7. Batch and streaming design

**Batch.** PySpark and Spark SQL apply explicit schemas, normalise time and units, classify quality outcomes, handle duplicates deterministically and reconcile input to dispositions before writing Silver. Preserve original timestamps and source zone details. The PROPOSED canonical timestamp is Coordinated Universal Time (UTC), conditional on documented source interpretation and daylight-saving ambiguity handling. Unresolved timestamps enter exceptions. Group validated rows by observation location, direction and event hour using documented aggregate semantics. A saved physical plan and corresponding stage evidence must show at least one distributed aggregation with partition exchange or shuffle. Write queryable Parquet and track input snapshots, rules, output keys and run IDs.

**Replay and windows.** Kafka carries a versioned envelope with a deterministic event ID, schema version, source, business key, original event time, replay time and historical replay flag. Flink validates the envelope, assigns event timestamps and uses per-partition watermarks with idle partition handling. A watermark expresses the stream's current event-time progress. Use keyed state to deduplicate with retention aligned to the replay and recovery horizon. PROPOSED final-only windows accept out-of-order events up to the watermark closure policy, then route late events to an exception output. Control end-of-replay watermark advancement and verify the final window closes. Route malformed messages separately. Record offset ranges, checkpoint and restart behavior, result-key uniqueness, and sink reconciliation. State only the delivery guarantee and scope demonstrated by evidence across the source, state and sink.

**Analytics and benchmarks.** Compare hourly road patterns, working days versus holidays, and traffic by available documented weather class. Weather enrichment requires verified alignment. Compare comma-separated values (CSV) versus Parquet and unpartitioned versus partitioned Parquet using equivalent TLC snapshots, projections, predicates, results and resources. Record cache and warm-up policy, plans, elapsed times, rows and at least three measurements per strategy pair with both strategies measured in each repetition.

## 8. Four data products

All product schemas below are PROPOSED design minima. The product suffix identifies its contract generation. The R1 release and run ID identify a particular verified build. Keep compatible reruns immutable and use a new contract version for breaking schema or semantic changes.

| Product | Producer and consumers | Grain and minimum fields | Version and validation |
| --- | --- | --- | --- |
| `traffic_hourly_v1` | Spark → analysts and ML | One row per source, event hour, observation location and direction. Hour, location, direction, historical road volume, unit, source, original time zone and time interpretation | v1. Check key uniqueness, nonnegative volume, temporal normalisation, provenance and independent query |
| `traffic_features_v1` | Spark → ML | One row per observation key and prediction cutoff. Time features, lag values and cutoffs, target road volume and target horizon, temporal split and source | v1. Verify each lag was available at cutoff, target is excluded from inputs, split boundaries and target horizons do not leak, and read-back preserves types |
| `road_image_manifest_v1` | Manifest builder → CV | One row per source image. Image ID, controlled path, byte size, format, label path, origin, split and availability | v1. Check unique IDs, permissions, size and integrity, label policy and access-aware read-back |
| `traffic_window_metrics_v1` | Flink → streaming analysts and display | One row per window, grouping and metric. Event-time window bounds, metric and unit, aggregation granularity, late-event policy, source and replay lineage | v1. Check expected window counts, bounds, late/duplicate behavior, result keys and restart read-back |

Each contract must carry field definitions and types, units, grain, keys and uniqueness, time semantics, source origin and licence, temporal and spatial coverage, version, quality rules and quality summary, row count and size, location, reproducible production method, reading/access instructions, and known limitations. Publish structured products as Parquet or queryable tables. The controlled image manifest can be shared according to source terms. Verify authorised reads before release.

## 9. Design tradeoffs

| Decision | Reason | Benefit | Cost or risk | Mitigation | Classification |
| --- | --- | --- | --- | --- | --- |
| HDFS versus approved distributed object store | Match distributed storage requirement | Verifiable layered reads and durability | Different credentials and commit semantics | Configure storage path and commit adapter, verify durability and Spark reads/writes | Distributed storage mandatory, HDFS PROPOSED |
| Spark standalone versus larger resource manager | Fit a course prototype | Smaller deployment | Cluster manager may be prescribed | Parameterise master and submission settings | Spark mandatory, standalone PROPOSED |
| Preserve CSV, JSON and Parquet Bronze bytes, write Silver/Gold Parquet | Preserve integrity and reduce query scans | Auditable raw inputs and typed columnar output | More storage and compaction needs | Retain immutable originals and tune file sizes | Typed, queryable products mandatory, specific format policy PROPOSED |
| Historical Kafka replay versus live sensors | Preserve source event times with repeatable inputs | Deterministic coverage and anomaly tests | Replay rate differs from field traffic | Record replay schedule and label every event | Replay PROPOSED, truthful labeling mandatory |
| Final Flink windows versus continuously updated results | Give consumers stable result keys | Simpler read-back and recovery checks | Deferred visibility and late exclusions | Record policy, side outputs and end-of-replay closure | Event-time windows mandatory, final-only PROPOSED |
| Separate products where join keys are unsupported | Preserve meaningful measures | Defensible results | Limited cross-source comparisons | Document coverage and evaluate keys before joining | Integrity requirement mandatory |
| Notebook or Streamlit versus custom frontend | Display audited platform outputs | Small presentation footprint | Stale exports | Bind output to a release manifest and run ID | Display mandatory, surface PROPOSED |
| Three DataNodes on one host | Demonstrate block placement and one service outage | Observable replicas and recovery | Shared host and disk failure domain | Verify placement and service restart, document topology limits | PROPOSED |

## 10. Paper walkthroughs

### Successful record

Expected behavior for `source_record_id=<SOURCE_RECORD_ID>`.

1. Identify the source file reference and immutable `<SNAPSHOT_ID>`. Resolve the raw row using its source locator.
2. Resolve `/data/bronze/uci-traffic/snapshot=<SNAPSHOT_ID>/` and the acquisition manifest containing the original hash and ingestion `<RUN_ID>`. Capture planned evidence in `evidence/AC01/ingestion.log`.
3. Apply schema, business key, nonnegative volume, uniqueness and timestamp rules. Record an accepted disposition and rule version in the quality report in `evidence/AC05/`.
4. Read the corresponding Silver row in its year/month partition with the normalised event timestamp, original time interpretation and source pointers.
5. Follow Spark to a Gold aggregate keyed by source, location, direction and event hour. Use the run manifest and `evidence/AC03/aggregation-plan.txt` to connect the aggregate with input files and reconciliation.
6. If replayed, locate its Kafka event by deterministic event ID and offset. It retains original event time separately from replay time.
7. Resolve the Flink result using the event-time window bounds and group key. Inspect the planned window and offset/checkpoint records in `evidence/AC04/`.
8. Resolve the product version and R1 release manifest. Read it through an independent consumer and reconcile expected schema, key and count in `evidence/AC07/read-back.log`. The manifest connects the release to its source snapshots and processing runs.

### Failure record

Expected behavior for `MALFORMED_TIMESTAMP` in an isolated test fixture.

1. Quality detects an unparseable required event timestamp during typed conversion. The timestamp rule assigns the row to rejected for this test.
2. Write its controlled exception record under `/data/rejected/uci-traffic/run_id=<RUN_ID>/`, with rule version, source path, record locator, run ID and reason code.
3. Count the row once toward rejected in `input = accepted + quarantined + rejected`. Verify its absence from Silver and from downstream Gold and replay inputs.
4. Save a redacted case result to `evidence/AC05/malformed-timestamp.md` and reference the disposition and reconciliation report there.
5. Block release promotion if an invalid row reaches a candidate, reconciliation fails, or the contract's quality gate fails. Record the reason in `evidence/AC07/publication.log`. A correctly excluded fixture belongs to its validation run and never enters real-source publication.

