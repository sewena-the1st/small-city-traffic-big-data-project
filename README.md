# Smart City Traffic Data Platform

This course prototype acquires independent traffic-related sources, preserves immutable raw observations, validates and classifies records, processes batch workloads with Spark, and replays historical events through Kafka and Flink. It produces versioned Parquet datasets, a controlled road-image manifest and visualisation backed by verified outputs. [Architecture](docs/architecture.md) · [Assessment requirements](docs/requirements.md)

## Host and resource requirements

Use Windows PowerShell 5.1, Docker Desktop in Linux-container mode, Docker Engine context `desktop-linux`, Docker Compose, Windows Python 3.12 and Git for Windows. Phase 1 observed Python 3.12.10, Docker Engine 29.10.1 and Compose v5.8.1, and verified `hello-world`. Container runtimes supply Hadoop, Spark, Kafka, Flink and the Java build environment. [Environment](docs/environment.md)

The roadmap suggests at least four cores, 16 GB RAM and 30–50 GB free disk as planning guidance. Phase 1 measured 16 logical processors, 15.82 GiB physical RAM, 7.67 GiB engine-visible RAM and 105.85 GiB free on the workspace drive. Use separate service groups for storage and ingestion, Spark batch, Kafka/Flink replay, then visualisation and evidence. Keep the required storage up across groups. Measure actual data, working files and replicas before the million-record run. Docker services share the same host failure domain.

## Repository layout

```text
configs/                 Environment, ports, storage, source and workload plans
contracts/               Proposed schemas for the four release products
docs/                    Architecture, requirements, catalogue and status
src/                     Python modules grouped by pipeline responsibility
flink-job/               Java application metadata and Maven Wrapper
scripts/                 Windows PowerShell entry point
tests/                   Unit, integration, quality, streaming and acceptance suites
data/                    Git-visible metadata and ignored local/restricted areas
outputs/                 Report and benchmark output locations
notebooks/               Later visualisation location
evidence/                Phase checks and AC01–AC09 evidence indexes
```

## Phase 2 validation in PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --requirement requirements.lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest --collect-only -q
.\.venv\Scripts\python.exe -m pytest -q tests/unit
.\.venv\Scripts\python.exe -m ruff check src tests scripts
docker compose config --quiet
.\scripts\platform.ps1 doctor
.\scripts\platform.ps1 config
.\scripts\platform.ps1 audit
```

`doctor`, `config` and `audit` are available now. The workflow commands `up`, `ingest`, `batch`, `benchmark`, `replay`, `stream`, `test-recovery`, `publish`, `verify`, `dashboard`, `evidence` and `stop` return exit 2 and identify their implementing phases. Phase 2 validates definitions and code. [Phase status](docs/phase-status.md)

## Configuration and controlled data

Compose has loopback-only published ports and Docker DNS names for internal communication. `.env.example` documents non-secret optional settings. If local overrides are needed, use a Git-ignored `.env` and coordinate port changes with `configs/ports.yaml`. Keep confidential values in approved local secret storage and keep them out of source, contracts, logs and evidence. Use named volumes for high-write service data and small bind mounts for project files.

Check upstream terms and course permissions before acquisition or redistribution. Store restricted imagery and private labels in approved controlled storage. Commit only eligible metadata, integrity information and manifests. Keep bulk datasets, downloaded source bytes and generated data out of Git. [Catalogue](docs/catalogue.md)

Record provenance and licences for third-party code, configurations, tools and datasets. Disclose generative AI assistance, independently verify generated materials, and record genuine auditable contributions. Measurements, tests and source permissions require evidence from actual work.

## Execution order

| Phase | Scope |
| --- | --- |
| 0 | Understand the assignment |
| 1 | Verify the host environment |
| 2 | Create the repository and lock dependencies |
| 3 | Build the HDFS cluster |
| 4 | Select and profile real data |
| 5 | Build ingestion and Bronze storage |
| 6 | Implement data quality checks |
| 7 | Build Spark batch processing |
| 8 | Build SQL analyses and run performance tests |
| 9 | Build Kafka historical replay |
| 10 | Build Flink event-time processing |
| 11 | Publish four versioned data products |
| 12 | Build verified-output visualisation |
| 13 | Test deployment and recovery |
| 14 | Prepare the final submission |

The JVM workload and service role configurations are proposals until their later runtime checks. The Python dependency lock targets Windows AMD64 Python 3.12. Flink and the other Linux services have separate image and application locks. [Versions and provenance](docs/versions.md)

