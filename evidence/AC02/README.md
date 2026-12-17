# AC02 HDFS distributed storage evidence

**Phase 3 status** PASSED. All eight PowerShell storage commands completed successfully. The three-block fixture was readable with a replica host offline and persisted across the four-daemon restart. The source and each read-back had the same SHA-256. [Phase 3 report](../../progress.md#phase-3--hdfs-distributed-storage)

This directory records Phase 3 run `phase3-163c3cffa6c949519d21812c9b8b98b7`. The local Git branch had no commits at execution. The HDFS checks use the pinned Linux AMD64 Hadoop 3.4.2 image with the Compose `storage` profile. Each log gives the exact commands and results available for its gate.

| Gate | Evidence |
| --- | --- |
| Image identity and startup | [Image acquisition](image-pull.txt), [Compose model](compose-config.txt), [service status and logs](service-status.txt) |
| HDFS readiness and persistence mounts | [Configuration read-back](hdfs-config.txt), [cluster report](dfsadmin-before.txt), [volume inventory](volume-inventory.txt) |
| Layered directories and roles | [Directory layout](directory-layout.txt), [owners, modes, ACLs and role probes](permissions.txt), [catalogue](../../docs/storage-catalogue.md) |
| Fixture write and read-back | [File status and fsck](fsck-before.txt), [replica hosts](replica-locations-before.txt), [source SHA-256](source-sha256.txt), [download SHA-256](download-sha256.txt) |
| DataNode outage and return | [Selected replica host and read-back](datanode-outage.txt), [live/dead report](dfsadmin-during-outage.txt), [outage fsck](fsck-during-outage.txt), [rejoin and recovery fsck](datanode-recovery.txt) |
| Controlled restart and scope | [Restart persistence](restart-persistence.txt), [same-host limits](storage-limitations.md), [storage design](../../docs/storage-design.md) |

Run the PowerShell commands in [the storage runbook](../../scripts/README.md) in order. The fixture is generated locally in ignored `data/local`. Spark read/write evidence belongs to Phase 7.

