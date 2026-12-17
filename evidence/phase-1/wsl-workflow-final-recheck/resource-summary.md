# Phase 1 WSL 2 workflow resource evidence

| Resource | Measured result |
| --- | --- |
| Host CPU | 16 logical CPUs, Windows x64 |
| Host memory | 16,987,074,560 bytes physical (15.82 GiB), 2,717,608 KiB free (2.59 GiB) |
| Workspace backing drive | C: NTFS, 510,773,235,712 bytes total, 112,040,206,336 bytes available (104.35 GiB) |
| Workspace size | 25 files, 113,943 bytes at the diagnostic snapshot |
| Docker Desktop engine visible from Windows | 16 logical CPUs, 8,231,190,528 bytes memory (7.67 GiB), overlayfs |
| Docker-managed storage | 1 image at 36.94 kB, containers, local volumes and build cache each 0B |
| Ubuntu | Current RAM, CPU visibility, native disk free space and mounted filesystem type UNKNOWN. Distribution stopped |
| Additional reservable data and Docker backing space | UNKNOWN |

**UNKNOWN for the requested WSL workload.** Current Ubuntu measurements and reservable backing space remain open. Host free space is measured and separate from guest free space. Proposed staging remains distributed storage and ingestion, Spark batch, Kafka/Flink replay, then visualisation and evidence. Measure replication, image bytes, compression, retention and peak scratch before claiming million-record capacity.
