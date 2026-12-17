# Smart City Traffic Data Platform progress

| Version | Date | Repository | Status |
| --- | --- | --- | --- |
| 0.9 | 2026-12-16 | smart-city-data-platform | Phase 0 = COMPLETE, Phase 1 = CONDITIONALLY COMPLETE, Phase 2 = COMPLETE, Phase 3 = COMPLETE, Phase 4 = BLOCKED |

## Phase 0 assignment map and architecture baseline

- [Architecture](docs/architecture.md) covers the component and trust boundaries, owners, storage paths, source roles, batch and streaming behavior, four product contracts, tradeoffs and two paper traces.
- [Requirements](docs/requirements.md) maps T01–T09 to acceptance criteria AC01–AC09, evidence and deliverables D01–D10. It includes the specification's 100-point rubric.
- [Decisions](docs/decisions.md) records unverified inputs, proposed choices and the resolution of differences between the course specification and roadmap.

## Completion evidence

A read-only Node.js documentation check verified section and metadata coverage, table structure, all nine task mappings and planned status values, ten submission deliverables, twelve unknowns, seven proposed defaults, three source reconciliations, the 100 marks, four product names, walkthrough evidence paths and relative document links. Both Mermaid diagrams passed static checks for fences, orientation, edge syntax and declared nodes. The diagrams were checked as text. The course documents were read from the user-supplied attachments. This phase started no services and downloaded no datasets. All assessed execution and evidence collection remain PLANNED.

## Phase 1 — Windows-host-Linux-containers final verification

**Status** CONDITIONALLY COMPLETE. **Resource classification** CONDITIONALLY READY for staged execution.

- `$PSVersionTable`, `Get-Location` and `Get-ComputerInfo` verified the Windows host and workspace.
- `docker version`, `docker compose version`, `docker context show` and both Docker info probes exited 0. Docker Desktop 4.102.0 reached Engine 29.10.1 in Linux mode from PowerShell, context `desktop-linux`, with Compose v5.8.1. `docker run --rm hello-world` used the cached image, printed the greeting and exited 0.
- `py -3.12 --version` and `py -0p` exited 0 and verified Python 3.12.10. The project must select that interpreter explicitly.
- Git 2.56.1.windows.2 responded. The initial four working-tree checks exited 128. After confirming the root via the Phase 0 documents, `git init -b main`, `git status` and all four read-only checks exited 0. The working tree is on `main` with no commits and no files staged.
- Host and Docker resource checks measured 16 logical CPUs, 15.82 GiB physical host RAM, 5.44 GiB free host RAM at sampling, 105.85 GiB free on C: and 7.67 GiB engine-visible RAM. Run storage and ingestion, Spark batch, Kafka/Flink replay, then visualisation and evidence as separate groups.

[Exact commands and exits](evidence/phase-1/command-status.md) · [Environment report](docs/environment.md) · [Version matrix](docs/versions.md) · [Evidence index](evidence/phase-1/README.md)

Earlier evidence is preserved. The current run used Windows PowerShell and issued no Ubuntu or WSL commands. Only the permitted cached smoke container ran. No project services or datasets were started or downloaded.

## Next phase

**Phase 2 — Create the project repository structure.** The Phase 1 gate is satisfied with the staging plan above. The local Git metadata already exists. Phase 2 awaits a new instruction.


## Phase 2 — Repository scaffold and dependency locking

**Phase 2 status** COMPLETE. The scaffold checks and external Spark version gate passed.

**Files created or modified** Added the README, profile-based Compose file, environment example, ignore rules, Python declarations and hashed lock, configuration files, contracts, module scaffold, validator, unit tests, PowerShell entry point, Java/Maven wrapper project, notebook placeholder, AC01–AC09 indexes and Phase 2 evidence. Updated the version record, catalogue, decision register and phase status.

**Observed versions** Windows PowerShell 5.1.26100.9818, Docker Desktop 4.102.0, Engine 29.10.1 in Linux mode, Compose v5.8.1, Windows Python 3.12.10, Git for Windows 2.56.1.windows.2.

**Locked versions and provenance** Official upstream Linux AMD64 manifests pin Hadoop 3.4.2, Spark/PySpark 3.5.8, Kafka 3.9.2, Flink 1.20.3, CPython 3.12.12 tools and the Temurin 17.0.17+10 build JDK. Maven Wrapper 3.3.4, Maven 3.9.11 and Flink Kafka connector 3.4.0-1.20 are recorded. The Windows Python lock contains 44 exact hashed wheels. [Versions and provenance](docs/versions.md)

**Commands executed** Ran all requested Compose, venv, clean-install, pip, Pytest, Ruff and PowerShell platform checks. Ran metadata lookups and one Spark image pull attempt. [Exact validations](evidence/phase-2/command-status.txt) · [Install log](evidence/phase-2/dependency-install.txt) · [Pull result](evidence/phase-2/spark-image-inspection.txt)

**Actual test results** Pytest collected 11 tests and all 11 passed. Invalid inputs reproduced the expected missing-key, invalid integer port, out-of-range replication, non-loopback, unknown-key, invalid-name and duplicate-key errors.

**Compose validation** `docker compose config --quiet` exited 0. The all-profile resolved model also matched declared services, pinned images and loopback ports.

**Dependency validation** Installed all 44 SHA-256 locked distributions from verified local PyPI wheels in the fresh Python 3.12 virtual environment. `pip check` exited 0 with no broken requirements.

**Lint validation** `ruff check src tests scripts` exited 0.

**Configuration validation** The typed loader and all-profile port and service checks passed. Static audit checked required files, image and package pins, git-ignore rules and likely credentials in text files.

**Platform command status** `doctor`, `config` and `audit` each exited 0. All 12 later-phase commands returned exit 2 with their implementation phase.

**Evidence paths** [Phase 2 evidence](evidence/phase-2/README.md) and [AC01–AC09 evidence plan](docs/requirements.md). No acceptance criterion has been executed in this phase.

**Course baseline** The course-provided baseline remains unconfirmed. Phase 2 uses the documented upstream locks.

**Resource and staging implications** Docker sees 7.67 GiB RAM. Stage storage and ingestion, Spark batch, Kafka/Flink replay, then visualisation and evidence. The measured workload budget and same-host recovery limits belong to their later phases.

**Confirmation that no project services or datasets were started/downloaded** No project containers or services were started and no project datasets were downloaded. The project container check returned no names. The data directories contain only their placeholders.

**Next phase at the Phase 2 checkpoint** Phase 3 storage verification.


## Phase 2 — Earlier Spark interpreter version-gate recheck

**Earlier status** BLOCKED at the version gate. Windows DNS and TCP 443 succeeded for the Registry and its content host. HTTPS returned Registry 401 and content-host root 403. The first exact-digest pull exited 1 on content-host DNS. The retry downloaded some layers, then exited 1 on Registry DNS for the same layer. No local image or interpreter verification ran.

The Compose and Python lockfile hashes match the earlier passing scaffold-validation snapshot. The locked stack and existing test results remain unchanged. [Version-gate evidence](evidence/phase-2/version-gate/README.md)

**Earlier action** Have the network administrator verify DNS and HTTPS access from Docker Desktop's backend to the documented Registry, authentication and content endpoints, including the approved Containers proxy route if required. Then retry the exact digest and inspect its interpreter. Phase 3 has not started. No project services or data downloads occurred.

## Phase 2 — External Spark version gate passed

The user reported Spark 3.5.8, PySpark 3.5.8, Scala 2.12.18, Java 17.0.17, and Python 3.10.12 inside the AMD64 Spark image. The verified digest matches the pin. The PySpark import through `spark-submit` succeeded. The direct `python3` import failure is inconclusive because it bypassed Spark’s configured Python environment. [Reported verification](evidence/phase-2/version-gate/result.md).

## Phase 3 — HDFS distributed storage

| Field | Result |
| --- | --- |
| Phase 3 status | COMPLETE |
| AC02 status | PASSED for Phase 3 HDFS storage. Spark I/O is a separate Phase 7 gate. |
| Storage profile | Compose `storage` on Docker Desktop Linux AMD64, network `platform`. |
| Compose services started | `namenode`, `datanode1`, `datanode2`, `datanode3`, `hadoop-client`. |
| Image references and digests | `docker.io/apache/hadoop:3.4.2@sha256:0f79c18d27a2b15984868a41e245b09c98daa5638b573b4dbd848be650f05635` for all five services. Docker inspected the exact digest after loading the hash-verified upstream archive. [Image evidence](evidence/AC02/image-pull.txt) |
| Named volumes | `smart-city-data-platform_namenode-metadata`, `smart-city-data-platform_datanode1-blocks`, `smart-city-data-platform_datanode2-blocks`, `smart-city-data-platform_datanode3-blocks`. [Volume inventory](evidence/AC02/volume-inventory.txt) |
| DataNode count | 3 before the outage, 2 during the outage, 3 after recovery and after the controlled restart. |
| Safe mode result | OFF at all verified readiness gates. |
| Replication result | All five services returned `hdfs://namenode:8020` and replication factor 2 with matching XML hashes. The baseline fixture had two replicas per block. [Effective configuration](evidence/AC02/hdfs-config.txt) |
| Directory and permission result | All eight paths verified as `hadoop:supergroup`, mode `770` with extended ACLs. Named reader and writer probes passed. Reader writes and outsider reads were denied. [Catalogue](docs/storage-catalogue.md) · [ACL evidence](evidence/AC02/permissions.txt) |
| Multi-block test result | The 3,145,728-byte fixture occupied three 1,048,576-byte blocks. `fsck` captured replica locations. The fixture is under a run-specific directory in Bronze to avoid overwriting earlier test files. [Baseline fsck](evidence/AC02/fsck-before.txt) |
| Source SHA-256 | `A1FEACF0D812BA4D0B0E463ED45BBD583CEA1DE55C54693116754B30B5794745`. |
| Downloaded SHA-256 | `A1FEACF0D812BA4D0B0E463ED45BBD583CEA1DE55C54693116754B30B5794745` in the baseline, outage and restart read-backs. [Baseline hash](evidence/AC02/download-sha256.txt) |
| Outage result | `datanode1` held a fixture replica and was stopped. HDFS marked it dead. The approved reader downloaded matching bytes with two DataNodes live. [Outage log](evidence/AC02/datanode-outage.txt) |
| Recovery result | `datanode1` rejoined. The fixture was healthy with zero under-replicated blocks and average replication 2.0. [Recovery evidence](evidence/AC02/datanode-recovery.txt) |
| Restart persistence result | The four HDFS daemons stopped and started. The eight directories and healthy three-block fixture persisted, the downloaded hash matched, and the four named volumes retained their creation timestamps. [Restart evidence](evidence/AC02/restart-persistence.txt) |
| Evidence paths | [AC02 index](evidence/AC02/README.md) · [PowerShell runbook](scripts/README.md) |
| Known same-host limitations | The test covers one logical DataNode outage and process restart. The three DataNodes share one host, engine, disk, power and network. The single NameNode remains a control-plane dependency. [Storage design](docs/storage-design.md) |
| Unresolved issues | No Phase 3 blockers. The optional `CODEX_PLAN.md` was absent, and Phase 0 documents supplied the baseline. [Decisions](docs/decisions.md) |
| Confirmation that no datasets were downloaded | No datasets were downloaded. The only HDFS payload was the locally generated fixture. No unrelated volumes were removed. |
| Next phase | Phase 4 remains planned. Phase 7 owns Spark I/O verification. |

## Phase 4 — Source catalogue and profiling

| Field | Result |
| --- | --- |
| Phase 4 status | BLOCKED on authorized KITTI files or an instructor-approved equivalent. Three source profiles verified. |
| AC01 status | Pending Phase 5 repeatable file and API ingestion and acceptance evidence. |
| Sources profiled | UCI Metro Interstate, Open-Meteo Historical and January 2024 NYC TLC Yellow Taxi. KITTI access and the zero-file manifest schema were recorded. |
| UCI status and counts | 48,204 rows, 40,575 valid distinct source hours, 5,445 repeated hours, 7,629 rows beyond the first per hour, 17 exact duplicate rows, zero conflicting traffic-volume hours and zero invalid timestamp parses. Segment ID and direction columns are absent. |
| Open-Meteo status and query | ERA5-Land at 44.95, −93.15 for June 1–3, 2018, GMT. 72 hours, zero null temperatures and 72 null precipitation values. The returned grid point was 45.0, −93.1. |
| NYC TLC status and distinct-record plan | 2,964,624 rows, 2,963,736 eligible distinct source tuples and zero exact duplicate full tuples. January 2024 alone clears the planning threshold. No source-unique trip ID was established. February Yellow Taxi is the extension if later quality rules leave fewer than one million. |
| KITTI status and access decision | BLOCKED. Zero observed images and labels. Requires authorized training files in ignored storage or instructor approval for an equivalent. |
| Official terms and license evidence | UCI and Open-Meteo data use CC BY 4.0 with attribution. Free Open-Meteo access has noncommercial and rate limits. TLC redistribution remains UNKNOWN. KITTI uses CC BY-NC-SA 3.0 and project release excludes restricted bytes. [Terms evidence](evidence/AC01/source-access.md) |
| Integrity hashes | Recorded in the [manifest](data/manifests/source-manifest.json), including UCI ZIP, gzip and decompressed CSV SHA-256. |
| Timezone decisions | Preserve original UCI and TLC timestamps without UTC conversion. Open-Meteo response uses GMT with offset zero. |
| Spatial and join decisions | Keep each source independent. UCI and Open-Meteo overlap in dates, but station-to-grid compatibility and UCI time conversion are unresolved. TLC zones and KITTI locations have separate meanings. |
| Scale thresholds and source plans | UCI clears 10,000 real rows. TLC clears 1,000,000 eligible distinct tuples for the batch plan. UCI has 40,575 parsed source hours for a future 10,000-event replay, pending timezone and repeated-hour policy. |
| Commands executed | `platform.ps1 profile -RunId phase4-20261216-final`, Python cached-snapshot replay, `platform.ps1 catalogue`, pytest, Ruff and the static configuration audit. Profiling exits 1 for blocked KITTI while preserving the three valid profiles. |
| Tests and validation | 26 unit tests passed. Ruff and catalogue validation passed. The static project configuration audit passed. Cached replay reproduced the acquired hashes, counts and schemas. |
| Evidence paths | [AC01 index](evidence/AC01/README.md) · [Profile JSON](outputs/reports/source-profile.json) · [Profile CSV](outputs/reports/source-profile.csv) · [Acquisition run](evidence/AC01/profile-run/phase4-20261216-final/) |
| Blocked or unknown items | KITTI access, TLC redistribution terms, and UCI/TLC source timezone conversion. `CODEX_PLAN.md` is absent. |
| Phase boundary | No services were started and no HDFS, Spark, Kafka or Flink workloads ran. No bulk source bytes or restricted files were committed. |
| Next phase | Phase 5 remains planned. |


## KITTI access preparation

| Field | Result |
| --- | --- |
| KITTI resolution status | BLOCKED · PENDING_USER_ACCESS. Profiler and contract prepared. |
| Authorized KITTI files | None supplied. |
| Image count | 0 |
| Label count | 0 |
| Paired count | 0 |
| Manifest status | Zero rows, contract read-back passed. Live profiler exited 2. |
| License/access evidence | [Official policy and terms](docs/kitti-access.md) · [AC01 access evidence](evidence/AC01/kitti-access/README.md) |
| Equivalent-source approval status | Not requested. Instructor request template prepared. No replacement selected. |
| Files created or modified | Access docs and checklist, image-source configuration, manifest contract, dedicated profiler and tests, source-profiler handoff, metadata reports and AC01 evidence. |
| Tests | 35 unit tests passed, including nine synthetic-only image tests. |
| Evidence paths | [Status](evidence/AC01/kitti-access/current-status.yaml) · [Run](evidence/AC01/kitti-access/profile-run/kitti-access-20261216/road-image-profile.json) |
| Remaining blocker | Authorized training images and labels or written approval for an equivalent followed by authorized files and successful validation. |
| Restricted bytes | No unauthorized files were downloaded or redistributed. |
| AC01 status | Pending Phase 5 ingestion evidence. |
| Next action | Supply authorized KITTI training files, or use the instructor approval template if KITTI access is unavailable. |
