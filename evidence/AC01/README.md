# AC01 source catalogue and ingestion evidence

**Phase 4 status** BLOCKED on authorized KITTI access. Three of four sources were profiled. **AC01 status** pending Phase 5 ingestion evidence.

| Source | Planned ingestion pattern | Observed Phase 4 outcome |
| --- | --- | --- |
| UCI Metro Interstate | Complete compressed file acquisition | 48,204 CSV rows and 40,575 distinct parsed source hours. |
| Open-Meteo Historical | Independent HTTPS API capture | 72 GMT hours. All precipitation values were null. |
| NYC TLC Yellow Taxi | Monthly Parquet acquisition | 2,964,624 January 2024 rows and 2,963,736 eligible distinct source tuples. |
| KITTI Object Detection | Authorized controlled-file inventory | BLOCKED. Zero observed images, labels or usable pairs. |

[Official source access and terms](source-access.md) · [Source inventory](source-inventory.yaml) · [Definitive acquisition run](profile-run/phase4-20261216-final/source-profile.json) · [Cached snapshot comparison](profile-run/phase4-20261216-replay/snapshot-comparison.txt) · [Method and PowerShell entry points](../../docs/source-profiling-method.md)

Phase 5 acceptance requires repeatable file and API ingestion, original-byte manifests, reconciled counts, and anomalous-record reporting. TLC redistribution terms remain unconfirmed. KITTI requires authorized files or instructor approval of an equivalent. The replay timezone rule for offset-free UCI hours remains open. Phase 4 performed local profiling only.


## KITTI access preparation

**BLOCKED** · **PENDING_USER_ACCESS**. No authorized images or labels were supplied. Counts are 0 images, 0 labels, 0 pairs and 0 manifest rows. The zero-row contract read-back passed and the local profiler returned exit 2. Equivalent approval has not been requested. The instructor request is prepared. All 35 unit tests passed, including nine synthetic-only image tests. No unauthorized files were downloaded or redistributed. AC01 remains pending Phase 5 ingestion evidence. [Files, terms and validation evidence](kitti-access/README.md) · [Progress details](../../progress.md#kitti-access-preparation)
