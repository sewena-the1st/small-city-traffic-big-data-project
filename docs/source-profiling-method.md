# Source profiling method

Run from Windows PowerShell 5.1 using the existing Python 3.12 virtual environment.

```powershell
.\scripts\platform.ps1 catalogue
.\scripts\platform.ps1 profile -RunId phase4-new-snapshot
.\.venv\Scripts\python.exe scripts/profile_sources.py --run-id phase4-repeat --from-run phase4-20261216-final
```

Use a new run ID each time. Each run preserves a config snapshot, command record, per-source results and evidence. Latest summaries are published at the fixed report and manifest paths. A replay verifies the retained cached bytes, URL, query, version and logical count against the previous inventory. Its original retrieval time remains intact. A fresh API call can produce a different raw hash even when the logical hourly observations match.

Requests streams new downloads into temporary files and sets bounded connect/read timeouts and transient retries. TLC ranges are assembled only after matching the official ETag, total length and requested byte span. Only format-appropriate content types are accepted. Some authoritative file servers omit or generalize binary MIME types, so ZIP and Parquet are independently parsed and checked. Artifacts are hashed at their byte boundary. UCI records include separate ZIP, gzip and decompressed CSV hashes. All source bytes, including the weather response, stay in ignored `data/local/profile-cache`.

UCI uses full CSV enumeration and keeps original timestamp strings. It counts exact rows, distinct valid hours, repeated timestamps and differing traffic counts independently. Sentinel names are explicit, with the holiday value `None` interpreted as the no-holiday category. PyArrow validates TLC metadata, streams batches and retains only digests for whole-record distinct counting. A deterministic full-field tuple hash collapses byte-equivalent canonical typed tuples, with conservative eligibility rules reported separately. The algorithm stores no synthetic records and memory scales with the number of distinct hashes. Source timestamp anomalies are reported even if outside the nominal month.

The source profiler consumes only the image metadata produced by the dedicated authorization-gated profiler. [Controlled KITTI access and validation](kitti-access.md)

