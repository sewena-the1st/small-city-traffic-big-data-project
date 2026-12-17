"""Acquire and publish immutable Bronze snapshots."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import requests
import yaml

if __package__:
    from . import profile_images, profile_sources
else:
    import profile_images
    import profile_sources

ROOT = Path(__file__).resolve().parents[1]
SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
HEX = re.compile(r"[a-f0-9]{64}")
HTTPS_HOSTS = {"archive.ics.uci.edu", "archive-api.open-meteo.com", "d37ci6vzurychx.cloudfront.net"}
TRANSIENT = {429, 500, 502, 503, 504}
MEDIA = {
    "application/zip",
    "application/x-zip-compressed",
    "application/octet-stream",
    "binary/octet-stream",
    "application/json",
    "application/vnd.apache.parquet",
    "",
}
STATES = (
    "DISCOVERED",
    "DOWNLOADING",
    "DOWNLOADED_TEMPORARY",
    "RESPONSE_VALIDATED",
    "HASHED",
    "FORMAT_VALIDATED",
    "RE_READ_VERIFIED",
    "MANIFEST_PREPARED",
    "ATOMIC_COMMIT",
    "VERIFIED",
)


class ValidationError(Exception):
    pass


class CollisionError(ValidationError):
    pass


class Blocked(ValidationError):
    pass


class Retryable(Exception):
    pass


def utc():
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def load(path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=profile_sources.UniqueLoader)


def digest(path):
    return profile_sources.hash_file(path)


def atom_json(path, data):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, default=str)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


def child(base, name):
    if not SAFE.fullmatch(name) or name in {".", ".."} or name.endswith("."):
        raise ValidationError("Invalid filename or identifier")
    path = base / name
    if path.resolve() != path or not path.resolve().is_relative_to(base.resolve()):
        raise ValidationError("Linked or escaped storage path")
    return path


def trusted_url(url, verify_host=True):
    value = urlsplit(url)
    if (
        value.scheme != "https"
        or value.username
        or value.password
        or value.query
        or value.fragment
        or value.port is not None
        or not value.hostname
        or (verify_host and value.hostname not in HTTPS_HOSTS)
    ):
        raise ValidationError("Unapproved or sensitive source URL")
    return url


def advance(run, state):
    run["states"].append({"state": state, "utc": utc()})


def stream_to(path, chunks, maximum, attempt):
    hashed = hashlib.sha256()
    first = b""
    with path.open("xb") as handle:
        for blob in chunks:
            if not blob:
                continue
            first = (first + blob[:256])[:256]
            attempt["bytes_received"] += len(blob)
            if attempt["bytes_received"] > maximum:
                raise ValidationError("Response exceeds byte limit")
            hashed.update(blob)
            handle.write(blob)
        handle.flush()
        os.fsync(handle.fileno())
    if not first or first.lstrip().lower().startswith((b"<", b"<!doctype")):
        raise ValidationError("Empty or HTML response body")
    return hashed.hexdigest()


def download(url, query, path, config, spec, run, get=requests.get, pause=time.sleep):
    for index in range(config["max_attempts"]):
        start = time.monotonic()
        attempt = dict(
            timestamp_utc=utc(),
            status_code=None,
            elapsed_seconds=0,
            bytes_received=0,
            error_class=None,
        )
        run["transport_attempts"].append(attempt)
        success = False
        try:
            with get(
                url,
                params=query,
                stream=True,
                allow_redirects=False,
                headers={"Accept-Encoding": "identity"},
                timeout=(config["connect_timeout_seconds"], config["read_timeout_seconds"]),
            ) as response:
                code = attempt["status_code"] = response.status_code
                resolved = urlsplit(response.url)
                endpoint = resolved._replace(query="").geturl()
                if endpoint != url or resolved.fragment:
                    raise ValidationError("Unexpected final response URL")
                if code in TRANSIENT:
                    raise Retryable()
                if code != 200:
                    raise ValidationError(f"Unexpected HTTP status {code}")
                media = response.headers.get("Content-Type", "").partition(";")[0].lower()
                if media not in MEDIA or (spec["format"] == "json" and media != "application/json"):
                    raise ValidationError("Unexpected response content type")
                if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                    raise ValidationError("Unexpected HTTP content encoding")
                length = response.headers.get("Content-Length")
                if length is not None and (
                    not length.isdecimal() or int(length) > spec["max_bytes"]
                ):
                    raise ValidationError("Invalid declared content length")
                try:
                    checksum = stream_to(
                        path, response.iter_content(65536), spec["max_bytes"], attempt
                    )
                except requests.exceptions.ChunkedEncodingError as error:
                    if length is not None and attempt["bytes_received"] != int(length):
                        raise ValidationError("Declared body length mismatch") from error
                    raise
                if length is not None and attempt["bytes_received"] != int(length):
                    raise ValidationError("Declared body length mismatch")
                success = True
                return checksum, utc()
        except (
            requests.ConnectionError,
            requests.Timeout,
            requests.exceptions.ChunkedEncodingError,
            Retryable,
        ) as error:
            attempt["error_class"] = type(error).__name__
            if index + 1 == config["max_attempts"]:
                raise ValidationError("Transport retries exhausted") from error
        except (ValidationError, OSError) as error:
            attempt["error_class"] = type(error).__name__
            raise
        finally:
            attempt["elapsed_seconds"] = round(time.monotonic() - start, 6)
            if not success:
                path.unlink(missing_ok=True)
        pause(config["backoff_seconds"] * (index + 1))
    raise ValidationError("No HTTP acquisition attempt")


def from_file(origin, destination, spec, run, timestamp):
    start = time.monotonic()
    attempt = dict(
        timestamp_utc=utc(), status_code=None, elapsed_seconds=0, bytes_received=0, error_class=None
    )
    run["transport_attempts"].append(attempt)
    try:
        with origin.open("rb") as handle:
            checksum = stream_to(
                destination, iter(lambda: handle.read(65536), b""), spec["max_bytes"], attempt
            )
        return checksum, timestamp
    except (ValidationError, OSError) as error:
        attempt["error_class"] = type(error).__name__
        raise
    finally:
        attempt["elapsed_seconds"] = round(time.monotonic() - start, 6)


def validate_format(path, spec, source):
    fmt = spec["format"]
    if fmt == "csv":
        result = profile_sources.uci(path, source)
        schema = result.pop("schema")
        rows = result.pop("row_count")
        anomalies = result
        anomalies.update(
            road_segment="ATR 301 dataset context",
            direction="westbound dataset context",
            timezone_rule="Original offset-free hours preserved; DST handling unknown",
        )
        distinct = None
    elif fmt == "json":
        result = profile_sources.weather(path, source)
        schema = result.pop("schema")
        rows = result.pop("row_count")
        anomalies = result
        anomalies["null_hourly_values"] = {f["field"]: f["null_count"] for f in schema}
        distinct = rows
    elif fmt == "parquet":
        result = profile_sources.tlc(path, source)
        schema = result.pop("schema")
        rows = result.pop("row_count")
        distinct = result.pop("conservative_distinct")
        anomalies = result
        anomalies["identity_limitation"] = source["candidate_business_key"]
    elif fmt == "image_manifest":
        rows_data = json.loads(path.read_text(encoding="utf-8"))
        schema = load(ROOT / "contracts/road_image_manifest_v1.yaml")["fields"]
        profile_images.validate_rows(rows_data, schema)
        if not rows_data or any(
            not r["label_available"]
            or r["access_status"] not in {"VERIFIED_LOCAL", "VERIFIED_EQUIVALENT"}
            for r in rows_data
        ):
            raise ValidationError("Image manifest lacks verified local asset pairs")
        rows = distinct = len(rows_data)
        anomalies = {"restricted_bytes_ingested": False}
    else:
        raise ValidationError("Unsupported format")
    if isinstance(schema, list):
        schema = [
            {
                k: f[k]
                for k in ("field", "raw_type", "normalized_type", "type", "unit", "nullable")
                if k in f and (k != "nullable" or fmt == "parquet")
            }
            for f in schema
        ]
    return rows, distinct, schema, anomalies


class Store:
    def __init__(self, config, root=ROOT):
        self.repo = root.resolve()
        self.base = (self.repo / config["local_root"]).resolve()
        if self.base != self.repo / config["local_root"] or not self.base.is_relative_to(
            self.repo / "data/local"
        ):
            raise ValidationError("Local ingestion root must be unlinked ignored storage")
        self.base.mkdir(parents=True, exist_ok=True)
        self.backend = config["backend"]
        self.remote = config["hdfs_root"]
        if self.backend not in {"local", "hdfs"} or self.remote != "/data/bronze":
            raise ValidationError("Unsupported Bronze backend or root")

    def hdfs(self, *args, expected=(0,)):
        result = subprocess.run(
            [
                "docker",
                "compose",
                "--profile",
                "storage",
                "exec",
                "-T",
                "-e",
                "HADOOP_USER_NAME=ingestion",
                "hadoop-client",
                "hdfs",
                "dfs",
                *args,
            ],
            cwd=self.repo,
            capture_output=True,
            timeout=120,
            check=False,
        )
        if result.returncode not in expected or (expected != (0,) and result.stderr):
            raise ValidationError(f"HDFS {args[0]} failed with exit {result.returncode}")
        return result

    def client_file(self, path):
        return "/phase3-test/" + path.relative_to(self.repo / "data/local").as_posix()

    def source(self, source_id):
        child(self.base, source_id)
        if self.backend == "hdfs":
            return f"{self.remote}/{source_id}"
        path = self.base / "data/bronze"
        for part in ("data", "bronze"):
            parent = self.base if part == "data" else self.base / "data"
            child(parent, part).mkdir(exist_ok=True)
        return child(path, source_id)

    def join(self, base, name):
        if isinstance(base, Path):
            return child(base, name)
        return f"{base}/{name}"

    def exists(self, path):
        if isinstance(path, Path):
            return path.exists()
        return self.hdfs("-test", "-e", path, expected=(0, 1)).returncode == 0

    def mkdir(self, path, parents=False):
        if isinstance(path, Path):
            path.mkdir(parents=parents, exist_ok=parents)
        else:
            self.hdfs("-mkdir", *(("-p",) if parents else ()), path)

    def read_json(self, path):
        if isinstance(path, Path):
            return json.loads(path.read_text(encoding="utf-8"))
        return json.loads(self.hdfs("-cat", path).stdout)

    def get(self, origin, target):
        if isinstance(origin, Path):
            shutil.copyfile(origin, target)
        else:
            self.hdfs("-get", origin, self.client_file(target))

    def put_file(self, path, destination):
        if isinstance(destination, Path):
            with destination.open("xb") as handle:
                handle.write(path.read_bytes())
        else:
            self.hdfs("-put", self.client_file(path), destination)

    def uri(self, source_id, sha, filename):
        logical = f"/data/bronze/{source_id}/snapshot={sha}/raw/{filename}"
        return ("hdfs://namenode:8020" if self.backend == "hdfs" else "local:") + logical

    def snapshot(self, source_id, sha):
        if not HEX.fullmatch(sha):
            raise ValidationError("Invalid snapshot hash")
        # '=' is part of this fixed directory prefix only.
        parent = self.source(source_id)
        return self.snapshot_at(parent, sha)

    def snapshot_at(self, parent, sha):
        name = "snapshot=" + sha
        if isinstance(parent, Path):
            path = parent / name
            if path != path.resolve():
                raise ValidationError("Linked snapshot")
            return path
        return f"{parent}/{name}"

    def prepare(self, local, remote):
        if self.backend == "hdfs":
            self.hdfs("-put", self.client_file(local), remote)
        else:
            local.rename(remote)

    def move(self, origin, destination):
        if self.backend == "hdfs":
            self.hdfs("-mv", origin, destination)
        else:
            origin.rename(destination)

    def delete_own(self, path):
        if self.backend == "hdfs":
            self.hdfs("-rm", "-r", "-skipTrash", path)
        else:
            shutil.rmtree(path)

    def release(self, path):
        if self.backend == "hdfs":
            self.hdfs("-rmdir", path)
        else:
            path.rmdir()


def settings(config_path):
    config = load(config_path)
    sources = load(ROOT / "configs/sources.yaml")
    profile_sources.validate(sources)
    if config["schema_version"] != 1 or not 1 <= config["max_attempts"] <= 5:
        raise ValidationError("Invalid ingestion configuration")
    for key in ("connect_timeout_seconds", "read_timeout_seconds", "backoff_seconds"):
        if not 0 < config[key] <= 120:
            raise ValidationError("Invalid ingestion timeout or backoff")
    for name, spec in config["sources"].items():
        child(ROOT, name)
        child(ROOT, spec["filename"])
        source = sources["sources"][spec["catalogue_id"]]
        if set(source["acquisition"]["request_parameters"]) != set(spec["request_keys"]):
            raise ValidationError("Unexpected or potentially sensitive request parameter")
        if spec["method"] in {"https", "retained"}:
            trusted_url(source.get("data_url") or source.get("endpoint"))
        if not 0 < spec["max_bytes"] <= 100_000_000:
            raise ValidationError("Invalid source byte limit")
        if spec["format"] == "parquet" and (
            source["source_version"] != "Yellow Taxi 2024-01"
            or not source["data_url"].endswith("/yellow_tripdata_2024-01.parquet")
        ):
            raise ValidationError("Unexpected taxi type or month")
    return config, sources["sources"]


def check_manifest(manifest):
    required = load(ROOT / "contracts/bronze_manifest_v1.yaml")["required"]
    if not set(required) <= manifest.keys() or manifest["manifest_version"] != 1:
        raise ValidationError("Manifest contract mismatch")
    for key in ("sha256", "schema_fingerprint"):
        if not HEX.fullmatch(manifest[key]):
            raise ValidationError("Invalid manifest digest")
    for key in ("retrieved_at_utc", "committed_at_utc"):
        if datetime.fromisoformat(manifest[key]).utcoffset() != UTC.utcoffset(None):
            raise ValidationError("Manifest UTC timestamp required")
    for key in ("byte_size", "logical_record_count"):
        if type(manifest[key]) is not int or manifest[key] <= 0:
            raise ValidationError("Invalid manifest byte or logical count")
    if manifest["acquisition_status"] != "COMMITTED" or manifest["integrity_status"] != "VERIFIED":
        raise ValidationError("Invalid manifest commit status")


def verify_snapshot(store, snapshot, source_id, spec, work, source=None, location=None):
    manifest = store.read_json(store.join(snapshot, "manifest.json"))
    check_manifest(manifest)
    filename = spec["filename"]
    expected_uri = store.uri(source_id, manifest["sha256"], filename)
    if manifest["storage_uri"] != expected_uri or manifest["backend"] != store.backend:
        raise ValidationError("Manifest storage location differs from the snapshot")
    if location is not None and location != store.snapshot(source_id, manifest["sha256"]):
        raise ValidationError("Manifest path does not match its digest")
    if manifest["source_id"] != source_id:
        raise ValidationError("Manifest source ID differs from the snapshot")
    schema = store.read_json(store.join(snapshot, "schema.json"))
    checksums = store.read_json(store.join(snapshot, "checksums.json"))
    if profile_sources.fingerprint(schema) != manifest["schema_fingerprint"]:
        raise ValidationError("Schema fingerprint mismatch")
    if checksums != {"sha256": manifest["sha256"], "byte_size": manifest["byte_size"]}:
        raise ValidationError("Checksum metadata mismatch")
    target = work / f"readback-{uuid.uuid4().hex}.bin"
    store.get(store.join(store.join(snapshot, "raw"), filename), target)
    if digest(target) != manifest["sha256"] or target.stat().st_size != manifest["byte_size"]:
        raise ValidationError("Committed raw byte integrity mismatch")
    if source is not None:
        rows, distinct, actual_schema, _ = validate_format(target, spec, source)
        if (rows, distinct, actual_schema) != (
            manifest["logical_record_count"],
            manifest["distinct_business_key_count"],
            schema,
        ):
            raise ValidationError("Independent logical count or schema mismatch")
    return manifest, target


def acquire(spec, source, config, run, target, store, work, replay, get):
    kind = spec["method"]
    if replay:
        snapshot = store.snapshot(run["source_id"], replay)
        original, cached = verify_snapshot(store, snapshot, run["source_id"], spec, work)
        run["acquisition_mode"] = "verified_snapshot_replay"
        checksum, timestamp = from_file(cached, target, spec, run, original["retrieved_at_utc"])
        return checksum, timestamp, replay
    if kind == "https":
        run["acquisition_mode"] = "official_https"
        checksum, timestamp = download(
            run["origin_url"], run["request_parameters"], target, config, spec, run, get=get
        )
        expected = source["profiling"]["raw_sha256"] if spec["format"] == "csv" else None
        return checksum, timestamp, expected
    if kind == "retained":
        run["acquisition_mode"] = "verified_phase4_official_retrieval"
        original = ROOT / source["profiling"]["local_path"]
        cache = ROOT / "data/local/profile-cache"
        if original.resolve() != original or not original.is_relative_to(cache):
            raise ValidationError("Untrusted retained snapshot path")
        if not original.is_file() or source["profiling"]["status"] != "valid":
            raise Blocked("Verified retained TLC bytes are missing")
        checksum, timestamp = from_file(
            original, target, spec, run, source["acquisition"]["retrieval_utc"]
        )
        return checksum, timestamp, source["profiling"]["raw_sha256"]
    configured = load(profile_images.CONFIG)
    report_path = ROOT / "outputs/reports/road-image-profile.json"
    if not report_path.is_file():
        raise Blocked("No authorized image profile")
    image_report = json.loads(report_path.read_text("utf-8"))
    status = image_report["status"]
    if status not in {"VERIFIED_LOCAL", "VERIFIED_EQUIVALENT"}:
        raise Blocked("No verified authorized image and label pairs")
    candidate = configured["image_sources"]["kitti_object_detection"]
    equivalent = candidate["equivalent"]
    requested = equivalent.get("controlled_root") if status == "VERIFIED_EQUIVALENT" else None
    current = profile_images.profile(ROOT, configured, run["run_id"], requested)
    if current["status"] != status:
        raise Blocked("Current local image authorization or file validation is incomplete")
    prior = json.loads((ROOT / "data/manifests/road_image_manifest_v1.json").read_text("utf-8"))
    prior_records = [{k: v for k, v in row.items() if k != "profile_run_id"} for row in prior]
    current_records = [
        {k: v for k, v in row.items() if k != "profile_run_id"} for row in current["rows"]
    ]
    if prior_records != current_records:
        raise ValidationError("Authorized image manifest differs from current controlled files")
    run["acquisition_mode"] = "authorized_local_metadata"
    run["origin_url"] = current_records[0]["origin"]
    checksum, timestamp = from_file(
        ROOT / "data/manifests/road_image_manifest_v1.json", target, spec, run, image_report["utc"]
    )
    return checksum, timestamp, None


def compatible(existing, candidate):
    candidate = json.loads(json.dumps(candidate, default=str))
    mutable = {"run_id", "retrieved_at_utc", "committed_at_utc"}
    return all(existing.get(key) == value for key, value in candidate.items() if key not in mutable)


def commit(store, work, prepared, candidate, spec, run):
    source_id, checksum = candidate["source_id"], candidate["sha256"]
    parent = store.source(source_id)
    store.mkdir(parent, parents=True)
    snapshot = store.snapshot_at(parent, checksum)
    lock = store.join(parent, "lock-" + checksum)
    store.mkdir(lock)
    staging = store.join(parent, "temporary-" + run["run_id"])
    stage_owned = published = False
    try:
        if store.exists(snapshot):
            existing, _ = verify_snapshot(store, snapshot, source_id, spec, work, location=snapshot)
            if not compatible(existing, candidate):
                raise CollisionError("Existing hash has incompatible manifest metadata")
            run["final_status"] = "REUSED_IDENTICAL_CONTENT"
        else:
            if store.exists(staging):
                raise CollisionError("Current run staging path already exists")
            stage_owned = True
            store.prepare(prepared, staging)
            verify_snapshot(store, staging, source_id, spec, work)
            store.move(staging, snapshot)
            published = True
            stage_owned = False
            verify_snapshot(store, snapshot, source_id, spec, work, location=snapshot)
            run["final_status"] = "COMMITTED"
        run["committed_sha256"] = checksum
        run["manifest_path"] = candidate["storage_uri"].rsplit("/raw/", 1)[0] + "/manifest.json"
        advance(run, "ATOMIC_COMMIT")
        advance(run, "VERIFIED")
        attempts = store.join(snapshot, "acquisition-attempts")
        where = store.join(attempts, run["run_id"] + ".json")
        entry = work / "attempt.json"
        atom_json(entry, run)
        if store.exists(where):
            raise CollisionError("Acquisition attempt ID already exists")
        store.put_file(entry, where)
    except (ValidationError, OSError, ValueError, subprocess.SubprocessError):
        if published:
            store.delete_own(snapshot)
        raise
    finally:
        try:
            if stage_owned and store.exists(staging):
                store.delete_own(staging)
        finally:
            store.release(lock)


def ingest(config, source, source_id, run_id, repo=ROOT, replay=None, get=requests.get):
    spec = config["sources"][source_id]
    run = dict(
        run_id=run_id,
        source_id=source_id,
        origin_url=source.get("data_url") or source.get("endpoint") or source["official_url"],
        request_parameters=source["acquisition"]["request_parameters"],
        started_at_utc=utc(),
        source_version=source["source_version"],
        format=spec["format"],
        states=[],
        transport_attempts=[],
    )
    advance(run, "DISCOVERED")
    try:
        store = Store(config, repo)
        child(store.base, run_id)
        with tempfile.TemporaryDirectory(prefix="ingest-", dir=store.base) as temp:
            work = Path(temp).resolve()
            prepared = work / "snapshot"
            raw = prepared / "raw"
            raw.mkdir(parents=True)
            target = child(raw, spec["filename"])
            advance(run, "DOWNLOADING")
            checksum, timestamp, expected = acquire(
                spec, source, config, run, target, store, work, replay, get
            )
            advance(run, "DOWNLOADED_TEMPORARY")
            advance(run, "RESPONSE_VALIDATED")
            run["received_sha256"] = checksum
            advance(run, "HASHED")
            reread = digest(target)
            run["temporary_reread_sha256"] = reread
            if reread != checksum or (expected and expected != checksum):
                raise ValidationError("Temporary or expected SHA-256 mismatch")
            rows, distinct, schema, anomalies = validate_format(target, spec, source)
            advance(run, "FORMAT_VALIDATED")
            advance(run, "RE_READ_VERIFIED")
            manifest = dict(
                manifest_version=1,
                run_id=run_id,
                source_id=source_id,
                source_name=spec["catalogue_id"],
                origin_url=run["origin_url"],
                retrieved_at_utc=timestamp,
                source_version=source["source_version"],
                request_parameters=run["request_parameters"],
                media_type=spec["media_type"],
                format=spec["format"],
                compression=spec["compression"],
                byte_size=target.stat().st_size,
                sha256=checksum,
                storage_uri=store.uri(source_id, checksum, spec["filename"]),
                backend=store.backend,
                schema_fingerprint=profile_sources.fingerprint(schema),
                logical_record_count=rows,
                distinct_business_key_count=distinct,
                partition_keys={"source_id": source_id, "snapshot": checksum},
                timezone=source["expected"]["timezone"],
                anomalies=anomalies,
                acquisition_status="COMMITTED",
                integrity_status="VERIFIED",
                committed_at_utc=utc(),
            )
            check_manifest(manifest)
            atom_json(prepared / "manifest.json", manifest)
            atom_json(prepared / "schema.json", schema)
            atom_json(
                prepared / "checksums.json",
                {"sha256": checksum, "byte_size": manifest["byte_size"]},
            )
            (prepared / "acquisition-attempts").mkdir()
            run.update(
                logical_record_count=rows,
                distinct_business_key_count=distinct,
                byte_size=manifest["byte_size"],
                retrieved_at_utc=timestamp,
                anomalies=anomalies,
                schema_fingerprint=manifest["schema_fingerprint"],
                backend=store.backend,
            )
            advance(run, "MANIFEST_PREPARED")
            commit(store, work, prepared, manifest, spec, run)
    except Blocked as error:
        run.update(
            final_status="PENDING_USER_ACCESS" if source_id == "kitti" else "BLOCKED",
            error=str(error),
        )
        advance(run, "FAILED")
    except (
        ValidationError,
        ValueError,
        TypeError,
        OSError,
        KeyError,
        subprocess.SubprocessError,
    ) as error:
        run.update(
            final_status="FAILED",
            error_class=type(error).__name__,
            error=str(error) if isinstance(error, ValidationError) else type(error).__name__,
        )
        advance(run, "FAILED")
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/ingestion.yaml")
    parser.add_argument("--run-id", default="bronze-" + uuid.uuid4().hex)
    parser.add_argument("--replay-sha256")
    args = parser.parse_args()
    try:
        config, sources = settings(args.config)
        spec = config["sources"][args.source]
        evidence = ROOT / "evidence/AC01/source-runs"
        evidence.mkdir(parents=True, exist_ok=True)
        record = child(evidence, args.run_id + ".json")
        with record.open("x", encoding="utf-8") as handle:
            run = ingest(
                config,
                sources[spec["catalogue_id"]],
                args.source,
                args.run_id,
                replay=args.replay_sha256,
            )
            contract = load(ROOT / "contracts/acquisition_attempt_v1.yaml")
            if not set(contract["required"]) <= run.keys() or any(
                not set(contract["transport_required"]) <= attempt.keys()
                for attempt in run["transport_attempts"]
            ):
                raise ValidationError("Acquisition attempt contract mismatch")
            json.dump(run, handle, indent=2, default=str)
            handle.write("\n")
        print(args.run_id, run["final_status"], run.get("manifest_path", ""), run.get("error", ""))
        return {
            "COMMITTED": 0,
            "REUSED_IDENTICAL_CONTENT": 0,
            "BLOCKED": 2,
            "PENDING_USER_ACCESS": 2,
        }.get(run["final_status"], 1)
    except (ValidationError, OSError, KeyError, ValueError, TypeError) as error:
        print(
            args.run_id,
            "FAILED",
            str(error) if isinstance(error, ValidationError) else type(error).__name__,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
