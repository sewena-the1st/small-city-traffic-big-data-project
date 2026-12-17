# Flink application metadata

The Maven Wrapper scripts come from the Apache Maven Wrapper 3.3.4 only-script distribution. The wrapper properties pin Maven 3.9.11 and its distribution SHA-256. Java release 17 matches the Flink Java 17 runtime. The approved candidate build image is in the [image lock](../configs/images.lock.yaml) and remains separate from Compose service roles.

Flink APIs, connector base and Hadoop filesystem libraries are cluster-provided. The shaded application artifact includes application dependencies such as the Kafka connector. Phase 10 will supply the cluster Hadoop classpath, verify JAR contents, and test an actual Kafka-to-Flink-to-sink round trip. Phase 2 did not build, submit or execute a Java job.

Run the wrapper only inside a later authorised Linux build container with the pinned JDK. The Windows host does not need a Java or Maven installation. [Version and provenance record](../docs/versions.md)

