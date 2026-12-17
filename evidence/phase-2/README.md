# Phase 2 evidence

- [Final validation commands and exits](command-status.txt)
- [Fresh Windows Python install and lock](dependency-install.txt)
- [Registry manifest metadata](images.json)
- [Maven Wrapper and Maven Central metadata](maven-metadata.txt)
- [Spark interpreter metadata and pull blocker](spark-image-inspection.txt)
- [Version and provenance records](../../docs/versions.md)

The 11 configuration tests, lint, resolved Compose model, and Phase 2 platform commands were exercised. Future platform commands returned their deliberate unavailable status. The project Docker container query returned no names and data directories contained only the three placeholders.

All six image manifest locks are present. Registry DNS failures blocked exact inspection of the Spark Python package. In the initial check, no Spark container ran and the pull stopped before image retrieval. Acceptance criteria AC01–AC09 remain planned.


## Spark version-gate recheck

Windows reached both Docker endpoints, but two exact-image pulls failed during daemon layer retrieval. [Current diagnostics and required action](version-gate/README.md)

## External Spark version gate passed

[Reported verification](version-gate/result.md).
