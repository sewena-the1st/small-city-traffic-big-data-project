# Phase 1 Windows-host-Linux-containers verification

| Version | Date | Repository | Status |
| --- | --- | --- | --- |
| 0.6 | 2026-12-14 | smart-city-data-platform | CONDITIONALLY COMPLETE |

All Windows host, Linux-container Docker, Python and Git gates passed. The resource budget calls for staged execution.

## Host and runtime

Windows PowerShell 5.1.26100.9818 Desktop edition ran on 64-bit Windows build 26300. Get-ComputerInfo returned Windows 10 Pro and WindowsVersion 2009. The host workflow uses Windows PowerShell and Docker Desktop Linux containers. User-installed Ubuntu and WSL integration are outside the Phase 1 gate.

Docker Desktop 4.102.0 (247973) reported a Windows amd64 client and Linux amd64 server, both at Engine 29.10.1. Compose v5.8.1 responded. The active context was `desktop-linux`, the OS type was `linux`, and both Docker info probes exited 0. The permitted `docker run --rm hello-world` printed `Hello from Docker!` and exited 0 using the cached image. No new pull was observed. [Docker evidence](../evidence/phase-1/docker-checks.txt)

## Python, Git and confirmed project root

`py -3.12 --version` exited 0 and reported Windows Python 3.12.10. `py -0p` listed 3.12 alongside 3.13 and the launcher default 3.15. Later project commands must explicitly select Python 3.12 and use a project virtual environment.

The Architecture, Requirements, Decisions and progress files identify the current workspace as the intended Phase 0 project. `CODEX_PLAN.md` remains absent and is recorded in the decision register. Windows Git 2.56.1.windows.2 responded. Before local initialisation the four working-tree checks each exited 128 and no root Git metadata existed. The authorised `git init -b main` exited 0 in the confirmed root. Then `git status` and all four read-only Git checks exited 0. The new root matches the workspace, the current branch is `main`, and the tree initially has untracked project files and no commits. Only local Git metadata was created. [PowerShell and Git evidence](../evidence/phase-1/powershell-checks.txt)

## Path and storage

The redacted project root is `C:\Users\<windows-user>\OneDrive\Desktop\bigdata-final-project` on C: NTFS. It has 53 characters with no spaces or non-ASCII characters. Its OneDrive location can affect file hydration and writable mount I/O. Actual sync and project bind-mount behaviour remain unverified. Plan small host bind mounts for source, configuration, contracts, manifests, reports and evidence. Prefer Docker named volumes for HDFS blocks, Kafka logs, Flink checkpoints, Spark shuffle and large raw or processed data. Use Windows host paths and PowerShell entry points. Container-internal scripts can use Linux syntax. [Decision register](decisions.md)

## Resource budget and staging

| Resource | Observed | Implication for later work |
| --- | --- | --- |
| CPU | 16 logical processors, 3100 MHz reported maximum | Use separate service groups and measure peak contention |
| Host RAM | 15.82 GiB physical, 5.44 GiB free at sampling | Recheck memory headroom before starting each service group |
| Docker resources | 16 CPU, 7.67 GiB engine-visible RAM | Stage Spark and streaming compute separately |
| Workspace drive | C: NTFS, 475.69 GiB total, 105.85 GiB free | Budget Docker images and volume growth against actual backing capacity |
| Secondary drive | D: NTFS with 801,718,341,632 bytes free | Capacity reservable for this project remains UNKNOWN |
| Docker storage | Before smoke, one cached image at 36.94 kB, no containers, local volumes or build cache | Recheck after adding project images and volumes |

**Resource classification CONDITIONALLY READY.** The roadmap's RAM, core and disk figures are planning targets. The engine's 7.67 GiB memory budget supports a staged plan, with workload capacity still to be measured. Replicated HDFS blocks, Docker images, Spark shuffle, Kafka retention, Flink checkpoints, Parquet, logs and evidence all contribute to peak demand. Docker virtual disk capacity and the million-record TLC workload footprint remain unverified.

1. Start storage and ingestion.
2. Run Spark batch with required storage available.
3. Release batch compute, then run Kafka and Flink replay while retaining required storage.
4. Run visualisation and collect evidence after the relevant outputs exist.

Measure peak memory, temporary data and persistent volume growth in each stage. The required distributed workloads, dataset volumes and acceptance evidence still apply. [Resource evidence](../evidence/phase-1/resource-summary.md)

## Completion

No missing Phase 1 tooling prerequisites remain. `CODEX_PLAN.md` is recorded as absent, and the delivered Phase 0 architecture, requirements, decisions and progress files establish the project root. Project resource and bind-mount measurements remain later workload checks. The [command log](../evidence/phase-1/command-status.md) records native exits, PowerShell outcomes and Git initialisation checks.

Only the permitted cached `hello-world` image ran. No project service or Compose stack was started, and no datasets were downloaded.

