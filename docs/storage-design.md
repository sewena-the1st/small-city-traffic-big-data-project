# HDFS storage design

The NameNode persists the namespace, file metadata and block mappings in its own named volume. The three DataNodes persist blocks in separate named volumes. HDFS targets two replicas per block. The client resolves paths through `hdfs://namenode:8020` and exchanges file bytes with the DataNodes. Compose service DNS supplies the internal names.

The common read-only Hadoop configuration sets the NameNode directory to `file:///var/lib/hdfs/name` and the DataNode directory to `file:///var/lib/hdfs/blocks`. These are container filesystem paths inside each service's volume. The NameNode UI uses a loopback host binding. Only the client mounts `data/local` at `/phase3-test` for deterministic fixture upload and read-back.

The pinned Hadoop image uses the documented starter with `ENSURE_NAMENODE_DIR` for initialisation. The PowerShell preflight must find a new NameNode volume and no existing DataNode volumes, and the one-off initialiser checks that the mounted volume is empty. Initialisation uses a writable copy of the canonical configuration and verifies that the image creates its namespace VERSION file. Routine startup checks for that file. Existing metadata is preserved. [Upstream Hadoop Compose example](https://apache.googlesource.com/hadoop/+/refs/heads/docker-hadoop-3.4.2/docker-compose.yaml) · [Hadoop starter](https://apache.googlesource.com/hadoop/+/refs/heads/docker-hadoop-runner-latest/scripts/starter.sh)

Named HDFS user ACLs express the teaching policy in the catalogue. The permission checks use Hadoop simple-mode identities. They demonstrate HDFS authorization for the declared identities. Restricted datasets require a separate approved authentication boundary because simple mode relies on client-asserted identities.

## Failure model

Stopping a replica-hosting DataNode tests logical block availability. The approved reader downloaded the three-block fixture with the same SHA-256 while datanode1 was dead and two DataNodes were live. Stopping and starting the storage daemons with the same named volumes tests persistence across process restarts. The NameNode is a single control-plane dependency. The three DataNodes share the same Windows host, Docker engine, physical storage, power and network. Physical-host and rack-loss resilience and production high availability are outside this test. Docker Desktop resource limits affect scheduling and recovery time.

The test heartbeat recheck interval is five seconds with a three-second DataNode heartbeat. The readiness script requires the observed live count and safe mode OFF, and never forces safe mode exit. Spark I/O is a separate Phase 7 gate. [Storage evidence](../evidence/AC02/README.md)
