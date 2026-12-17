# Windows-native Phase 1 resource evidence

| Measurement | Observed value |
| --- | --- |
| Host CPU | 16 logical processors, reported maximum 3100 MHz |
| Host memory | 16,987,074,560 bytes physical (15.82 GiB). Windows reported 16,588,940 KiB visible and 724,212 KiB free at sampling |
| Workspace drive | C: NTFS, 510,773,235,712 bytes total (475.69 GiB), 113,407,893,504 bytes available (105.62 GiB) from Get-Volume |
| Other measured drive | D: NTFS, 1,000,186,310,656 total bytes, 801,718,341,632 available. Availability for project reservation UNKNOWN |
| Windows workspace | 53-character path, no spaces or non-ASCII characters, under OneDrive. Source bind mounts remain unverified |
| Docker engine resources | 16 logical CPUs, 8,231,190,528 bytes memory (7.67 GiB), overlayfs |
| Docker managed usage before smoke | Images, containers, local volumes and build cache each 0B. The smoke image was subsequently pulled |

**CONDITIONALLY READY for staged prototype execution.** Approximately 8 GB engine-visible memory and low host free memory at sampling warrant reduced concurrency and a fresh host headroom check before running project services. Stage storage and ingestion, then Spark batch, then Kafka and Flink replay, then visualisation and evidence. Keep storage active where needed. Docker virtual disk capacity, reservable backing space, actual dataset sizes and peak replication, retention, checkpoint and shuffle footprints remain unmeasured. These measurements do not establish capacity for the million-record workload.

