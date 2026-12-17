# External Spark version gate

**PASSED.** User-reported verification on 2026-12-16 confirmed Spark 3.5.8, PySpark 3.5.8, Scala 2.12.18, Java 17.0.17 and Python 3.10.12 in the AMD64 image. The PySpark import through spark-submit succeeded. The direct python3 import failure is inconclusive because it bypassed the configured Spark Python environment.

Verified digest `sha256:541b2112c59fadc44639620d77644a2a0131738ec1e7262da56f3c3137d9686e` matches the [Compose pin](../../../compose.yaml).
