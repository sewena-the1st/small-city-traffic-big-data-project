# Phase 1 Windows-host-Linux-containers compatibility matrix

| Version | Date | Repository | Status |
| --- | --- | --- | --- |
| 0.6 | 2026-12-14 | smart-city-data-platform | CONDITIONALLY COMPLETE |

| Layer | Observed value | Required or proposed value | Status |
| --- | --- | --- | --- |
| Windows | 64-bit build 26300. Windows 10 Pro, WindowsVersion 2009 as reported | Windows host | VERIFIED |
| PowerShell | 5.1.26100.9818 Desktop edition | Host shell | VERIFIED |
| Docker Desktop | 4.102.0 (247973) | Selected runtime. Course baseline pending | VERIFIED |
| Docker Engine | Client and server 29.10.1. Server Linux amd64 | Linux containers | VERIFIED |
| Docker Compose | v5.8.1 | Compose host entry point | VERIFIED |
| Docker context | desktop-linux | Intended Docker Desktop context | VERIFIED |
| Docker smoke | Cached hello-world, greeting printed, exit 0 | Successful Linux container run | VERIFIED |
| Python | 3.12.10 from `py -3.12`, launcher also lists 3.13 and 3.15 | Explicit Windows 3.12 virtual environment for later project steps | VERIFIED |
| Git | 2.56.1.windows.2 | Git for Windows | VERIFIED |
| Repository | `C:\Users\<windows-user>\OneDrive\Desktop\bigdata-final-project`, C: NTFS, Git root on `main` with no commits | Confirmed Windows Git working tree | VERIFIED |

Hadoop, Spark, Kafka, Flink, Java, Python packages and connector versions remain unpinned. [Exact checks](../evidence/phase-1/command-status.md)


## Phase 2 upstream locks — 2026-12-14

The Phase 1 Windows tooling observations above are retained. The course-provided baseline remains UNKNOWN. The following are proposed project selections from official upstream artifacts. Registry metadata confirmed Linux AMD64 for all six digests. No project image was added to Docker by the registry checks. Runtime service and cross-component tests belong to their respective later phases. [Registry evidence](../evidence/phase-2/images.json)

| Component | Exact tag | Linux AMD64 manifest digest | Provenance and licence | Rationale |
| --- | --- | --- | --- | --- |
| Apache Hadoop | `3.4.2` | `sha256:0f79c18d27a2b15984868a41e245b09c98daa5638b573b4dbd848be650f05635` | [Official upstream](https://hub.docker.com/r/apache/hadoop/tags), Apache-2.0 Apache publisher | HDFS server and CLI share the same release and configuration. |
| Apache Spark and PySpark | `3.5.8-scala2.12-java17-python3-ubuntu` | `sha256:541b2112c59fadc44639620d77644a2a0131738ec1e7262da56f3c3137d9686e` | [Official upstream](https://spark.apache.org/docs/3.5.8/), Apache-2.0 Apache publisher | Scala 2.12, Java 17, bundled Hadoop 3.3.4 client distribution and Python-enabled image. The Spark client and both workers share the same image. |
| Apache Kafka | `3.9.2` | `sha256:f5f8605794dce59d1d566f63667682771c2fec9e96088b0d6a5ef0f8476dd4b2` | [Official upstream](https://kafka.apache.org/downloads.html), Apache-2.0 Apache publisher | Official JVM broker with KRaft support. Single broker for this teaching prototype. |
| Apache Flink | `1.20.3-scala_2.12-java17` | `sha256:1d9abf0e8338f0dbb8d5a41a6cddb152779d17b7568845e03ea576f571fd0c05` | [Official upstream](https://flink.apache.org/downloads/), Apache-2.0 Docker Official Image | Flink 1.20 release line with Scala 2.12 and Java 17, compatible with Kafka connector 3.4.0. |
| CPython tools and disabled dashboard | `3.12.12-slim-bookworm` | `sha256:2986c55feb36e6cae00fa1fefb454283e4b33f35e75ff8bdd123b134130be301` | [Official upstream](https://hub.docker.com/_/python), PSF Python, Docker Official Image | 3.12 series for future Linux-side tooling. Windows wheel lock applies to the host. |
| Eclipse Temurin build JDK | `17.0.17_10-jdk-jammy` | `sha256:1a81c5a86757bc34a0caa6d9e2431da55a5130c25d1ec601b514a817fab7d490` | [Official upstream](https://hub.docker.com/_/eclipse-temurin), Eclipse Adoptium, OpenJDK GPL-2.0 with Classpath Exception, Docker Official Image | Java 17 matches the configured compiler release. Reserved for a later build container. |

The Spark image recipe installs distribution `python3` and includes PySpark 3.5.8 from the same Spark release. Driver and workers use that image's `python3` explicitly. The recipe's Java 17 Jammy base implies Python 3.10. The external version gate subsequently confirmed Python 3.10.12. The host lock excludes PySpark. Hadoop guarantees Hadoop 3 client/server wire compatibility within the major version, supporting the proposed bundled Hadoop 3 Spark client against HDFS 3.4.2. The [published Spark POM](https://central.sonatype.com/artifact/org.apache.spark/spark-parent_2.12/3.5.8) records the client dependency. Prove actual read/write in later integration. [Spark documentation](https://spark.apache.org/docs/3.5.8/) · [Spark image recipe](https://github.com/apache/spark-docker/tree/master/3.5.8/scala2.12-java17-python3-ubuntu) · [Hadoop compatibility](https://hadoop.apache.org/docs/r3.4.3/hadoop-project-dist/hadoop-common/AdminCompatibilityGuide.html)

Flink 1.20.3 runs with image JDK 17.0.18+8 and the prospective JDK build image supplies 17.0.17+10. Java compilation targets release 17. The connector parent declares Flink 1.20.0 and Kafka client 3.4.0. Apache lists connector 3.4.0 for the 1.20.x line. Version-negotiated Kafka protocol compatibility supports the proposed 3.9.2 broker pairing. The Phase 10 round trip will verify the ensemble. Add the Hadoop client libraries to the cluster classpath before using HDFS checkpoints, keeping the cluster APIs and Hadoop dependencies outside the application JAR. The Phase 2 Compose definitions reserve named checkpoint volumes. [Flink downloads and connector matrix](https://flink.apache.org/downloads/) · [Flink Hadoop dependencies](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/configuration/advanced/) · [Kafka protocol](https://kafka.apache.org/protocol)

### Maven project locks

Official Apache-2.0 Maven Central artifacts pinned in `flink-job/pom.xml`. Java artifacts are portable bytecode, with the job and build targets set to Linux AMD64 in the selected containers. Maven Wrapper 3.3.4 only-script distribution SHA-256 `6cb584c2bc907b849a0b931d8266d3ff3214cdd3127115ed4f49fb7176413d36`. The wrapper pins Maven 3.9.11 with distribution SHA-256 `0d7125e8c91097b36edb990ea5934e6c68b4440eef4ea96510a0f6815e7eeadb`. [Wrapper release](https://github.com/apache/maven-wrapper/releases/tag/maven-wrapper-3.3.4) · [Wrapper properties](../flink-job/.mvn/wrapper/maven-wrapper.properties)

| Component | Version | Artifact source | Scope and compatibility |
| --- | --- | --- | --- |
| org.apache.flink:flink-streaming-java | 1.20.3 | [Maven Central](https://central.sonatype.com/artifact/org.apache.flink/flink-streaming-java/1.20.3) | Runtime-provided Java stream API |
| org.apache.flink:flink-clients | 1.20.3 | [Maven Central](https://central.sonatype.com/artifact/org.apache.flink/flink-clients/1.20.3) | Runtime-provided submission classes |
| org.apache.flink:flink-connector-base | 1.20.3 | [Maven Central](https://central.sonatype.com/artifact/org.apache.flink/flink-connector-base/1.20.3) | Runtime-provided connector interfaces |
| org.apache.flink:flink-hadoop-fs | 1.20.3 | [Maven Central](https://central.sonatype.com/artifact/org.apache.flink/flink-hadoop-fs/1.20.3) | Runtime-provided Flink filesystem adapter |
| org.apache.flink:flink-connector-kafka | 3.4.0-1.20 | [Maven Central](https://central.sonatype.com/artifact/org.apache.flink/flink-connector-kafka/3.4.0-1.20) | Application dependency, connector supports Flink 1.20 |
| org.apache.hadoop:hadoop-client | 3.4.2 | [Maven Central](https://central.sonatype.com/artifact/org.apache.hadoop/hadoop-client/3.4.2) | Provided outside application JAR, aligned with the NameNode release |
| org.apache.maven.plugins:maven-clean-plugin | 3.4.1 | [Maven Central](https://central.sonatype.com/artifact/org.apache.maven.plugins/maven-clean-plugin/3.4.1) | Build-time lifecycle plugin |
| org.apache.maven.plugins:maven-resources-plugin | 3.3.1 | [Maven Central](https://central.sonatype.com/artifact/org.apache.maven.plugins/maven-resources-plugin/3.3.1) | Build-time lifecycle plugin |
| org.apache.maven.plugins:maven-compiler-plugin | 3.14.0 | [Maven Central](https://central.sonatype.com/artifact/org.apache.maven.plugins/maven-compiler-plugin/3.14.0) | Build-time lifecycle plugin |
| org.apache.maven.plugins:maven-surefire-plugin | 3.5.4 | [Maven Central](https://central.sonatype.com/artifact/org.apache.maven.plugins/maven-surefire-plugin/3.5.4) | Build-time lifecycle plugin |
| org.apache.maven.plugins:maven-jar-plugin | 3.4.2 | [Maven Central](https://central.sonatype.com/artifact/org.apache.maven.plugins/maven-jar-plugin/3.4.2) | Build-time lifecycle plugin |
| org.apache.maven.plugins:maven-shade-plugin | 3.6.1 | [Maven Central](https://central.sonatype.com/artifact/org.apache.maven.plugins/maven-shade-plugin/3.6.1) | Build-time lifecycle plugin |

The pinned Maven metadata and wrapper checks are configuration-level evidence. The Java job was not built or submitted during Phase 2. Phase 10 owns shaded JAR inspection and cluster classpath verification.


### Host Python lock — 2026-12-14

The hash-pinned Windows AMD64 CPython 3.12 lock resolved and installed 44 distributions into the fresh virtual environment from verified PyPI wheels. The Windows wheel hashes apply to the host, with the Linux image runtime locked separately. Streamlit requires Pandas, Altair and their transitive packages. They are not direct project dependencies. PyArrow 21.0.0 satisfies Streamlit 1.51.0's declared upper bound. No host PySpark was installed. Each entry's artifact SHA-256 is in requirements.lock.txt. Source and licences are from official PyPI wheel metadata.

| Package | Exact entry | Source | Declared licence | Role |
| --- | --- | --- | --- | --- |
| altair | 5.5.0 | [PyPI](https://pypi.org/project/altair/5.5.0/) | BSD License | Required by streamlit |
| attrs | 26.1.0 | [PyPI](https://pypi.org/project/attrs/26.1.0/) | MIT | Required by jsonschema, referencing |
| blinker | 1.9.0 | [PyPI](https://pypi.org/project/blinker/1.9.0/) | MIT License | Required by streamlit |
| cachetools | 6.2.6 | [PyPI](https://pypi.org/project/cachetools/6.2.6/) | MIT | Required by streamlit |
| certifi | 2026.11.20 | [PyPI](https://pypi.org/project/certifi/2026.11.20/) | Mozilla Public License 2.0 (MPL 2.0) | Required by requests |
| charset-normalizer | 3.5.3 | [PyPI](https://pypi.org/project/charset-normalizer/3.5.3/) | MIT | Required by requests |
| click | 8.5.1 | [PyPI](https://pypi.org/project/click/8.5.1/) | BSD-3-Clause | Required by streamlit |
| colorama | 0.4.6 | [PyPI](https://pypi.org/project/colorama/0.4.6/) | BSD License | Required by pytest |
| confluent-kafka | 2.12.2 | [PyPI](https://pypi.org/project/confluent-kafka/2.12.2/) | Apache Software License | Direct requirement |
| gitdb | 4.0.12 | [PyPI](https://pypi.org/project/gitdb/4.0.12/) | BSD License | Required by GitPython |
| GitPython | 3.2.1 | [PyPI](https://pypi.org/project/GitPython/3.2.1/) | BSD-3-Clause | Required by streamlit |
| idna | 3.22 | [PyPI](https://pypi.org/project/idna/3.22/) | BSD-3-Clause | Required by requests |
| iniconfig | 2.3.1 | [PyPI](https://pypi.org/project/iniconfig/2.3.1/) | MIT | Required by pytest |
| Jinja2 | 3.1.6 | [PyPI](https://pypi.org/project/Jinja2/3.1.6/) | BSD License | Required by altair, pydeck |
| jsonschema | 4.26.0 | [PyPI](https://pypi.org/project/jsonschema/4.26.0/) | MIT | Required by altair |
| jsonschema-specifications | 2025.9.1 | [PyPI](https://pypi.org/project/jsonschema-specifications/2025.9.1/) | MIT | Required by jsonschema |
| MarkupSafe | 3.0.4 | [PyPI](https://pypi.org/project/MarkupSafe/3.0.4/) | BSD-3-Clause | Required by Jinja2 |
| narwhals | 2.31.0 | [PyPI](https://pypi.org/project/narwhals/2.31.0/) | MIT | Required by altair |
| numpy | 2.5.5 | [PyPI](https://pypi.org/project/numpy/2.5.5/) | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | Required by pandas, pydeck, streamlit |
| packaging | 25.0 | [PyPI](https://pypi.org/project/packaging/25.0/) | Apache Software License | Required by altair, pytest, streamlit |
| pandas | 2.3.3 | [PyPI](https://pypi.org/project/pandas/2.3.3/) | BSD License | Required by streamlit |
| pillow | 12.0.0 | [PyPI](https://pypi.org/project/pillow/12.0.0/) | MIT-CMU | Direct requirement |
| pluggy | 1.7.0 | [PyPI](https://pypi.org/project/pluggy/1.7.0/) | MIT License | Required by pytest |
| protobuf | 6.33.6 | [PyPI](https://pypi.org/project/protobuf/6.33.6/) | BSD-3-Clause | Required by streamlit |
| pyarrow | 21.0.0 | [PyPI](https://pypi.org/project/pyarrow/21.0.0/) | Apache Software License | Direct requirement |
| pydeck | 0.9.4 | [PyPI](https://pypi.org/project/pydeck/0.9.4/) | Apache-2.0 | Required by streamlit |
| Pygments | 2.21.0 | [PyPI](https://pypi.org/project/Pygments/2.21.0/) | BSD-2-Clause | Required by pytest |
| pytest | 9.0.1 | [PyPI](https://pypi.org/project/pytest/9.0.1/) | MIT | Direct requirement |
| python-dateutil | 4.0.0 | [PyPI](https://pypi.org/project/python-dateutil/4.0.0/) | BSD-3-Clause | Required by pandas |
| pytz | 2026.6 | [PyPI](https://pypi.org/project/pytz/2026.6/) | MIT License | Required by pandas |
| PyYAML | 6.0.3 | [PyPI](https://pypi.org/project/PyYAML/6.0.3/) | MIT License | Direct requirement |
| referencing | 0.37.0 | [PyPI](https://pypi.org/project/referencing/0.37.0/) | MIT | Required by jsonschema, jsonschema-specifications |
| requests | 2.32.5 | [PyPI](https://pypi.org/project/requests/2.32.5/) | Apache Software License | Direct requirement |
| rpds-py | 2026.9.1 | [PyPI](https://pypi.org/project/rpds-py/2026.9.1/) | MIT | Required by jsonschema, referencing |
| ruff | 0.14.5 | [PyPI](https://pypi.org/project/ruff/0.14.5/) | MIT License | Direct requirement |
| smmap | 5.0.3 | [PyPI](https://pypi.org/project/smmap/5.0.3/) | BSD License | Required by gitdb |
| streamlit | 1.51.0 | [PyPI](https://pypi.org/project/streamlit/1.51.0/) | Apache Software License | Direct requirement |
| tenacity | 9.2.1 | [PyPI](https://pypi.org/project/tenacity/9.2.1/) | Apache-2.0 | Required by streamlit |
| toml | 0.10.2 | [PyPI](https://pypi.org/project/toml/0.10.2/) | MIT License | Required by streamlit |
| tornado | 6.6.2 | [PyPI](https://pypi.org/project/tornado/6.6.2/) | Apache Software License | Required by streamlit |
| typing_extensions | 4.16.0 | [PyPI](https://pypi.org/project/typing_extensions/4.16.0/) | PSF-2.0 | Required by altair, referencing, streamlit |
| tzdata | 2026.6 | [PyPI](https://pypi.org/project/tzdata/2026.6/) | Apache-2.0 (wheel declaration) | Required by pandas, python-dateutil |
| urllib3 | 2.8.0 | [PyPI](https://pypi.org/project/urllib3/2.8.0/) | MIT | Required by requests |
| watchdog | 6.0.0 | [PyPI](https://pypi.org/project/watchdog/6.0.0/) | Apache Software License | Required by streamlit |

## Earlier Phase 2 Spark version-gate recheck — 2026-12-14

**Earlier status** BLOCKED. Windows DNS and TCP 443 worked for the Registry and the content host. HTTPS returned Registry 401 and content-host root 403. The Docker Desktop daemon reached the manifest, then exited 1 resolving `production.cloudfront.docker.com` during blob retrieval. A single retry downloaded several layers but exited 1 resolving `registry-1.docker.io` for the same layer. Both failures reported a direct route without an HTTPS proxy for the request.

The pinned Linux AMD64 manifest and Compose selection agree. Spark/PySpark 3.5.8 and Python 3.10 family remain the upstream expectation. The driver and workers are pinned to the same image and select its `python3`. The exact bundled executable and patch, local image architecture, and packaged Spark/PySpark comparison were unverified in that attempt. The Windows Python 3.12 lock is separate from the container runtime. [Version-gate evidence](../evidence/phase-2/version-gate/README.md)

## External Spark version gate passed

User-reported verification on 2026-12-16 confirmed Spark 3.5.8, PySpark 3.5.8, Scala 2.12.18, Java 17.0.17 and Python 3.10.12 in the AMD64 image. The PySpark import through spark-submit succeeded. The direct python3 import failure is inconclusive because it bypassed the configured Spark Python environment. [Reported verification](../evidence/phase-2/version-gate/result.md).
