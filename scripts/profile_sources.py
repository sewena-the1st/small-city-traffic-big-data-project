"""Profile official snapshots and write repository-safe evidence."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import subprocess
import time
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as parquet
import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/sources.yaml"
CACHE = ROOT / "data/local/profile-cache"
EVIDENCE = ROOT / "evidence/AC01"
UNKNOWN = "UNKNOWN"
URLS = {
    "uci_metro_interstate": "https://archive.ics.uci.edu/dataset/492/metro+interstate+traffic+volume",
    "open_meteo_historical": "https://open-meteo.com/en/docs/historical-weather-api",
    "nyc_tlc_trips": "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page",
    "kitti_object_detection": "https://www.cvlibs.net/datasets/kitti/eval_object.php",
}
JSON_TYPES = {"application/json"}
FILE_TYPES = {
    "",
    "binary/octet-stream",
    "application/octet-stream",
    "application/zip",
    "application/x-zip-compressed",
    "application/vnd.apache.parquet",
}
UCI_FIELDS = {
    "holiday": ("string", "", "US national and regional holidays; None means no holiday"),
    "temp": ("float", "K", "Hourly average air temperature"),
    "rain_1h": ("float", "mm", "Rain amount in the hour"),
    "snow_1h": ("float", "mm", "Snow amount in the hour"),
    "clouds_all": ("integer", "%", "Cloud coverage"),
    "weather_main": ("string", "", "Broad weather class"),
    "weather_description": ("string", "", "More specific weather description"),
    "date_time": ("timestamp", "", "Original offset-free hour; described as local CST by UCI"),
    "traffic_volume": ("integer", "vehicles/hour", "Westbound traffic count at ATR 301"),
}


class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate YAML keys instead of silently replacing values."""


def unique_mapping(loader, node):
    result = {}
    for key, value in node.value:
        name = loader.construct_object(key)
        if name in result:
            raise ValueError(f"Repeated YAML key {name}")
        result[name] = loader.construct_object(value, deep=True)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def validate(config):
    if config["schema_version"] != 1 or set(config["sources"]) != set(URLS):
        raise ValueError("Expected source schema version 1 with the four official sources")
    if config["joins"]:
        raise ValueError("Cross-source joins have no approved spatial and temporal evidence")
    if "distinct" not in config["scale"]["batch"]["rule"]:
        raise ValueError("Scale plan must specify distinct-record logic")
    for name, source in config["sources"].items():
        if source["official_url"] != URLS[name]:
            raise ValueError(f"Unexpected official URL for {name}")
        if any(
            not str(source["license"].get(key) or "").strip()
            for key in ("name", "source_url", "notes")
        ):
            raise ValueError(f"{name} has blank license metadata")
        value = source["acquisition"]["retrieval_utc"]
        if value != UNKNOWN and (not isinstance(value, str) or not value.endswith("Z")):
            raise ValueError(f"{name} timestamp must be UTC with Z suffix")
        if value != UNKNOWN:
            datetime.fromisoformat(value)
        profile = source["profiling"]
        if profile["status"] not in {"planned", "valid", "blocked", "unavailable", "malformed"}:
            raise ValueError(f"Invalid status for {name}")
        digest = profile.get("raw_sha256", UNKNOWN)
        if digest != UNKNOWN and not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError(f"Invalid SHA-256 for {name}")
        fields = source["fields"]
        if not fields or len(set(fields)) != len(fields):
            raise ValueError(f"Empty or repeated fields for {name}")
        if (
            name in {"uci_metro_interstate", "nyc_tlc_trips"}
            and source["expected"]["timezone"] != UNKNOWN
        ):
            raise ValueError(f"Timezone must remain UNKNOWN for {name}")
    sources = config["sources"]
    if sources["uci_metro_interstate"]["fields"] != list(UCI_FIELDS):
        raise ValueError("UCI expected fields differ from the official schema")
    api = sources["open_meteo_historical"]
    query = api["acquisition"]["request_parameters"]
    if set(query) != {
        "latitude",
        "longitude",
        "start_date",
        "end_date",
        "timezone",
        "models",
        "hourly",
    }:
        raise ValueError("Incomplete or unexpected API query parameter")
    if api["fields"] != ["time", *query["hourly"].split(",")]:
        raise ValueError("Weather query and field list differ")
    if sources["kitti_object_detection"]["license"]["redistribution_allowed"] is not False:
        raise ValueError("KITTI raw bytes must be restricted")


def now():
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def canonical(value):
    return json.dumps(value, default=str, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def hash_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def write(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(body, encoding="utf-8")
    tmp.replace(path)


def js(path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False, default=str) + "\n")


def download(url, query, target, allowed, provenance):
    for attempt in range(1, 4):
        entry = {"attempt": attempt, "utc": now(), "url": url, "parameters": query}
        provenance.append(entry)
        try:
            with requests.get(url, params=query, stream=True, timeout=(10, 45)) as response:
                entry.update(
                    http_status=response.status_code,
                    final_url=response.url,
                    headers={
                        key: val
                        for key, val in response.headers.items()
                        if key.lower()
                        in {
                            "content-type",
                            "content-length",
                            "last-modified",
                            "date",
                            "etag",
                            "content-encoding",
                        }
                    },
                )
                response.raise_for_status()
                media = response.headers.get("Content-Type", "").partition(";")[0].lower()
                if media not in allowed:
                    raise ValueError(f"Unexpected Content-Type {media!r}")
                temp = target.with_suffix(".part")
                with temp.open("wb") as handle:
                    for chunk in response.iter_content(1024 * 1024):
                        handle.write(chunk)
                temp.replace(target)
                entry["retrieval_utc"] = now()
                return entry
        except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as error:
            entry["error"] = str(error)
            status = entry.get("http_status")
            if attempt == 3 or (status and status not in {429, 500, 502, 503, 504}):
                raise
            time.sleep(attempt)
    raise RuntimeError("Exhausted HTTP retries")


def ranged_parquet(url, target, provenance):
    """Retrieve the official monthly file in bounded, version-checked ranges."""
    probe = {"url": url, "utc": now(), "range": "bytes=0-3"}
    provenance.append(probe)
    with requests.get(url, headers={"Range": "bytes=0-3"}, timeout=(10, 20)) as response:
        probe["http_status"] = response.status_code
        tag = response.headers.get("ETag")
        match = re.fullmatch(r"bytes 0-3/(\d+)", response.headers.get("Content-Range", ""))
        if response.status_code != 206 or not tag or not match or response.content != b"PAR1":
            raise ValueError("Official Parquet range and version probe failed")
    size = int(match[1])
    probe.update(etag=tag, size=size)

    def fetch(bounds):
        start, end, entry = bounds
        for attempt in range(1, 4):
            entry["attempt"] = attempt
            try:
                headers = {"Range": f"bytes={start}-{end}", "If-Match": tag}
                with requests.get(url, headers=headers, stream=True, timeout=(10, 30)) as response:
                    entry["http_status"] = response.status_code
                    response.raise_for_status()
                    if (
                        response.status_code != 206
                        or response.headers.get("ETag") != tag
                        or response.headers.get("Content-Range") != f"bytes {start}-{end}/{size}"
                        or response.headers.get("Content-Type", "").partition(";")[0].lower()
                        not in FILE_TYPES
                    ):
                        raise ValueError("Parquet response range or version changed")
                    content = response.content
                    if len(content) != end - start + 1:
                        raise ValueError("Truncated Parquet range")
                    entry["bytes"] = len(content)
                    return content
            except requests.RequestException as error:
                entry["error"] = str(error)
                if attempt == 3 or entry.get("http_status") in {401, 403, 404, 412}:
                    raise
                time.sleep(attempt)
        raise RuntimeError("Exhausted range retries")

    tasks = []
    chunk = 2 * 1024 * 1024
    for start in range(0, size, chunk):
        end = min(start + chunk, size) - 1
        entry = {"range": f"bytes={start}-{end}", "utc": now()}
        provenance.append(entry)
        tasks.append((start, end, entry))
    temp = target.with_suffix(".ranges.part")
    with temp.open("wb") as handle, ThreadPoolExecutor(max_workers=6) as pool:
        for content in pool.map(fetch, tasks):
            handle.write(content)
    temp.replace(target)
    receipt = {"url": url, "etag": tag, "file_size_bytes": size, "retrieval_utc": now()}
    provenance.append(receipt)
    return receipt


def uci(path, source):
    with zipfile.ZipFile(path) as archive:
        members = [name for name in archive.namelist() if name.endswith(".csv.gz")]
        if len(members) != 1:
            raise ValueError("Expected one CSV gzip in UCI ZIP")
        compressed = archive.read(members[0])
    content = gzip.decompress(compressed)
    reader = csv.DictReader(io.StringIO(content.decode("utf-8"), newline=""))
    if reader.fieldnames != source["fields"]:
        raise ValueError(f"Unexpected CSV schema {reader.fieldnames}")
    low, high, hours, traffic = {}, {}, Counter(), {}
    missing = {name: Counter() for name in reader.fieldnames}
    invalid, holidays, weather, seen = [], Counter(), Counter(), set()
    duplicates = rows = 0
    for row in reader:
        rows += 1
        if None in row or None in row.values():
            raise ValueError(f"Malformed CSV field count at source row {rows}")
        values = tuple(row.values())
        duplicates += values in seen
        seen.add(values)
        holidays[row["holiday"]] += 1
        weather[row["weather_main"]] += 1
        for name, raw in row.items():
            if raw.upper() in {"", "NA", "N/A", "NULL", "NAN"}:
                missing[name][raw] += 1
                continue
            if name == "date_time":
                try:
                    value = datetime.strptime(raw, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    if len(invalid) < 10:
                        invalid.append(raw)
                    missing[name]["invalid timestamp"] += 1
                    continue
                hours[raw] += 1
                traffic.setdefault(raw, set()).add(row["traffic_volume"])
            else:
                kind = UCI_FIELDS[name][0]
                value = int(raw) if kind == "integer" else float(raw) if kind == "float" else raw
            low[name] = min(low.get(name, value), value)
            high[name] = max(high.get(name, value), value)
    fields = []
    for name, (kind, unit, notes) in UCI_FIELDS.items():
        fields.append(
            dict(
                field=name,
                source_name="uci_metro_interstate",
                source_type="file",
                raw_type="CSV text",
                normalized_type=kind,
                unit=unit,
                nullable=bool(missing[name]),
                missing_tokens=dict(missing[name]),
                min_value=low.get(name),
                max_value=high.get(name),
                timezone_semantics=UNKNOWN if kind == "timestamp" else "not_applicable",
                notes=notes,
            )
        )
    repeated = {hour: count for hour, count in hours.items() if count > 1}
    conflicts = {hour: sorted(vals) for hour, vals in traffic.items() if len(vals) > 1}
    return dict(
        row_count=rows,
        schema=fields,
        distinct_valid_hours=len(hours),
        invalid_timestamp_count=missing["date_time"]["invalid timestamp"],
        invalid_timestamp_samples=invalid,
        timestamp_examples=list(hours)[:5],
        repeated_hours=len(repeated),
        extra_timestamp_rows=sum(repeated.values()) - len(repeated),
        conflicting_hours=len(conflicts),
        conflict_examples=dict(list(conflicts.items())[:10]),
        repeated_hour_examples=dict(list(repeated.items())[:10]),
        exact_duplicates=duplicates,
        holiday_values=dict(holidays),
        weather_categories=dict(weather),
        archive_member=members[0],
        gzip_bytes=len(compressed),
        gzip_sha256=hashlib.sha256(compressed).hexdigest(),
        csv_sha256=hashlib.sha256(content).hexdigest(),
        csv_bytes=len(content),
        assignment_fields_absent=["road segment", "direction"],
    )


def weather(path, source):
    payload = json.loads(path.read_bytes())
    hourly, units = payload["hourly"], payload["hourly_units"]
    query = source["acquisition"]["request_parameters"]
    if set(hourly) != set(source["fields"]) or set(units) != set(hourly):
        raise ValueError("Historical API schema changed")
    if payload["timezone"] not in {"GMT", "UTC"} or payload["utc_offset_seconds"] != 0:
        raise ValueError("Expected zero-offset GMT response")
    times = [datetime.fromisoformat(value) for value in hourly["time"]]
    expected_rows = (
        datetime.fromisoformat(query["end_date"]) - datetime.fromisoformat(query["start_date"])
    ).days * 24 + 24
    if (
        len(times) != expected_rows
        or times[0].date().isoformat() != query["start_date"]
        or times[-1].date().isoformat() != query["end_date"]
    ):
        raise ValueError("Unexpected weather time bounds")
    if any(
        (right - left).total_seconds() != 3600
        for left, right in zip(times[:-1], times[1:], strict=True)
    ):
        raise ValueError("Weather hours are not consecutive")
    fields = []
    for name in source["fields"]:
        values = hourly[name]
        if len(values) != len(times):
            raise ValueError(f"Length mismatch for {name}")
        if name != "time" and any(
            type(value) not in (int, float) for value in values if value is not None
        ):
            raise ValueError(f"Non-numeric weather value for {name}")
        observed = [value for value in values if value is not None]
        fields.append(
            dict(
                field=name,
                type="ISO8601 hour" if name == "time" else "number",
                unit=units[name],
                null_count=len(values) - len(observed),
                min=min(observed, default=None),
                max=max(observed, default=None),
            )
        )
    return dict(
        row_count=len(times),
        schema=fields,
        response_metadata={key: val for key, val in payload.items() if key != "hourly"},
        model_requested=query["models"],
        category="Historical reanalysis",
        logical_sha256=fingerprint(hourly),
    )


def tlc(path, source):
    table = parquet.ParquetFile(path)
    schema = table.schema_arrow
    if schema.names != source["fields"]:
        raise ValueError(f"Unexpected TLC schema {schema.names}")
    for field in ("tpep_pickup_datetime", "tpep_dropoff_datetime"):
        if (
            not str(schema.field(field).type).startswith("timestamp[")
            or schema.field(field).type.tz
        ):
            raise ValueError(f"Unexpected timestamp type for {field}")
    counts, anomalies, minimum, maximum = Counter(), Counter(), {}, {}
    eligible_hashes, full_hashes = set(), set()
    pickup = "tpep_pickup_datetime"
    dropoff = "tpep_dropoff_datetime"
    key_columns = ["VendorID", pickup, dropoff, "PULocationID", "DOLocationID"]
    columns = {name: index for index, name in enumerate(schema.names)}
    month = source["source_version"].rsplit(" ", 1)[-1]
    rows = 0
    for batch in table.iter_batches(batch_size=32768):
        arrays = [column.to_pylist() for column in batch.columns]
        for name, column in zip(schema.names, batch.columns, strict=True):
            counts[name] += column.null_count
        for values in zip(*arrays, strict=True):
            rows += 1
            start, end = values[columns[pickup]], values[columns[dropoff]]
            for name, value in ((pickup, start), (dropoff, end)):
                if value is not None:
                    minimum[name] = min(minimum.get(name, value), value)
                    maximum[name] = max(maximum.get(name, value), value)
            period_ok = start is not None and start.strftime("%Y-%m") == month
            time_ok = start is not None and end is not None and end > start
            distance = values[columns["trip_distance"]]
            fare = values[columns["fare_amount"]]
            anomalies["pickup_outside_month"] += start is not None and not period_ok
            anomalies["missing_or_nonpositive_duration"] += not time_ok
            anomalies["negative_distance"] += distance is not None and distance < 0
            anomalies["negative_fare"] += fare is not None and fare < 0
            digest = hashlib.sha256(canonical(values).encode()).digest()
            full_hashes.add(digest)
            if (
                period_ok
                and time_ok
                and all(values[columns[name]] is not None for name in key_columns)
            ):
                eligible_hashes.add(digest)
    if rows != table.metadata.num_rows:
        raise ValueError("Parquet metadata and streamed count differ")
    return dict(
        row_count=rows,
        schema=[
            dict(field=f.name, type=str(f.type), nullable=f.nullable, null_count=counts[f.name])
            for f in schema
        ],
        row_groups=table.num_row_groups,
        min_timestamps=minimum,
        max_timestamps=maximum,
        anomalies=dict(anomalies),
        exact_duplicates=rows - len(full_hashes),
        distinct_payloads=len(full_hashes),
        conservative_distinct=len(eligible_hashes),
        identity_required=key_columns,
        audit_method="PyArrow streamed batches; canonical ordered tuple SHA-256 distinct",
    )


def kitti(source):
    """Read metadata from the dedicated authorization-gated image profiler."""
    report = ROOT / "outputs/reports/road-image-profile.json"
    metadata = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
    status = metadata.get("status", "BLOCKED")
    images = metadata.get("image_count", 0)
    labels = metadata.get("label_count", 0)
    return dict(
        row_count=metadata.get("manifest_row_count", 0),
        schema=source["fields"],
        images=images,
        labels=labels,
        file_count=images + labels,
        usable_pairs=metadata.get("paired_count", 0),
        missing_images=metadata.get("missing_images", []),
        missing_labels=metadata.get("missing_labels", []),
        status="valid" if status in {"VERIFIED_LOCAL", "VERIFIED_EQUIVALENT"} else "blocked",
    )


def process(name, source, cache, prior=None):
    acquired = []
    url = source.get("endpoint") or source.get("data_url") or source.get("access_url")
    query = source["acquisition"]["request_parameters"]
    result = dict(
        source_name=name,
        source_type=source["source_type"],
        official_url=source["official_url"],
        data_url_or_endpoint=url,
        source_version=source["source_version"],
        period_or_query_window=query or source["expected"]["temporal_scope"],
        retrieval_utc=UNKNOWN,
        local_path=UNKNOWN,
        file_size_bytes=UNKNOWN,
        raw_sha256=UNKNOWN,
        logical_row_count=UNKNOWN,
        file_count=UNKNOWN,
        schema_fingerprint=UNKNOWN,
        license_reference=source["license"]["source_url"],
        redistribution_status=source["license"]["redistribution_allowed"],
        timezone_status=source["expected"]["timezone"],
        geographic_scope=source["expected"]["geographic_scope"],
        business_grain=source["expected"]["business_grain"],
        candidate_business_key=source["candidate_business_key"],
        limitations=source["limitations"],
        acquisition_attempts=acquired,
        request_parameters=query,
        status="valid",
    )
    try:
        if name == "kitti_object_detection":
            details = kitti(source)
            result.update(
                status=details["status"],
                file_count=details["file_count"],
                local_path=source["profiling"]["controlled_root"],
                retrieval_utc=source["acquisition"]["retrieval_utc"],
            )
        else:
            methods = {
                "uci_metro_interstate": (uci, "metro-interstate.zip", FILE_TYPES),
                "open_meteo_historical": (weather, "archive-response.json", JSON_TYPES),
                "nyc_tlc_trips": (tlc, "yellow-tripdata-2024-01.parquet", FILE_TYPES),
            }
            method, filename, media = methods[name]
            path = cache / filename
            if prior is None:
                if name == "nyc_tlc_trips":
                    receipt = ranged_parquet(url, path, acquired)
                else:
                    receipt = download(url, query, path, media, acquired)
            else:
                if (
                    prior["status"] != "valid"
                    or prior["data_url_or_endpoint"] != url
                    or prior["request_parameters"] != query
                    or prior["source_version"] != source["source_version"]
                ):
                    raise ValueError("Prior snapshot does not match the configured source identity")
                path = (ROOT / prior["local_path"]).resolve()
                if (
                    not path.is_relative_to(CACHE.resolve())
                    or hash_file(path) != prior["raw_sha256"]
                ):
                    raise ValueError("Prior snapshot cache or hash does not match")
                acquired.extend(prior["acquisition_attempts"])
                receipt = prior
            result.update(
                retrieval_utc=receipt["retrieval_utc"],
                file_count=1,
                local_path=path.relative_to(ROOT).as_posix(),
                file_size_bytes=path.stat().st_size,
                raw_sha256=hash_file(path),
            )
            if source["source_type"] == "api":
                result["request_identity"] = fingerprint(
                    [name, url, query, source["source_version"]]
                )
            details = method(path, source)
            if prior is not None and details["row_count"] != prior["logical_row_count"]:
                raise ValueError("Prior logical row count does not match")
        result.update(
            details=details,
            logical_row_count=details["row_count"],
            schema_fingerprint=fingerprint(
                [
                    (f.get("field"), f.get("normalized_type", f.get("type")), f.get("unit"))
                    if isinstance(f, dict)
                    else f
                    for f in details["schema"]
                ]
            ),
        )
        schema_lock = source["profiling"].get("schema_fingerprint", UNKNOWN)
        if schema_lock != UNKNOWN and schema_lock != result["schema_fingerprint"]:
            raise ValueError("Observed schema differs from the configured profile fingerprint")
    except requests.RequestException as error:
        result.update(status="unavailable", error=str(error))
    except (ValueError, TypeError, KeyError, OSError, zipfile.BadZipFile) as error:
        result.update(status="malformed", error=str(error).replace(str(ROOT), "<workspace>"))
    return result


def save_csv(path, results):
    cols = (
        "source_name",
        "status",
        "retrieval_utc",
        "logical_row_count",
        "file_count",
        "file_size_bytes",
        "raw_sha256",
        "schema_fingerprint",
        "error",
    )
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(results)
    write(path, out.getvalue())


def evidence(run, results, config):
    u, w, t, k = results
    ud, wd, td, kd = (r.get("details", {}) for r in results)
    for filename, result in (
        ("uci-access.txt", u),
        ("nyc-tlc-access.txt", t),
        ("kitti-access.txt", k),
    ):
        js(run / filename, {key: value for key, value in result.items() if key != "details"})
    for filename, payload in {
        "uci-schema.txt": ud.get("schema", UNKNOWN),
        "uci-counts.txt": {
            key: ud.get(key, UNKNOWN)
            for key in (
                "row_count",
                "distinct_valid_hours",
                "exact_duplicates",
                "holiday_values",
                "weather_categories",
                "invalid_timestamp_samples",
            )
        },
        "uci-repeated-hours.txt": {
            key: ud.get(key, UNKNOWN)
            for key in (
                "repeated_hours",
                "extra_timestamp_rows",
                "conflicting_hours",
                "conflict_examples",
                "repeated_hour_examples",
            )
        },
        "uci-hashes.txt": {
            "raw_sha256": u["raw_sha256"],
            "gzip_sha256": ud.get("gzip_sha256", UNKNOWN),
            "csv_sha256": ud.get("csv_sha256", UNKNOWN),
        },
        "open-meteo-request.json": {
            "endpoint": w["data_url_or_endpoint"],
            "parameters": w["request_parameters"],
            "request_identity": w.get("request_identity", UNKNOWN),
        },
        "open-meteo-response-metadata.json": {
            "attempts": w["acquisition_attempts"],
            "error": w.get("error"),
            **wd,
        },
        "open-meteo-hash.txt": {
            "raw_sha256": w["raw_sha256"],
            "logical_sha256": wd.get("logical_sha256", UNKNOWN),
        },
        "nyc-tlc-schema.txt": td.get("schema", UNKNOWN),
        "nyc-tlc-counts.txt": {key: value for key, value in td.items() if key != "schema"},
        "kitti-manifest-summary.txt": kd,
    }.items():
        js(run / filename, payload)
    write(
        run / "nyc-tlc-scale-plan.md",
        f"# Yellow Taxi scale plan\n\n"
        f"January 2024 returned {t['logical_row_count']} rows and {t['file_size_bytes']} bytes. "
        f"The eligible distinct count is {td.get('conservative_distinct', UNKNOWN)}. "
        "Collapse equal typed source tuples after filtering to January pickups with increasing "
        "timestamps and non-null vendor and zone IDs. "
        "Preserve ineligible and duplicate originals for quality assessment. If below 1,000,000, "
        "profile February 2024 Yellow Taxi and deduplicate across months. "
        "Budget at least twice the sum of selected compressed file sizes for raw HDFS replication, "
        "plus a separately measured working and output allowance.\n",
    )
    write(
        run / "failures-and-limitations.md",
        "# Outcomes\n\n"
        + "\n".join(
            f"- {r['source_name']} — {r['status']}. "
            + " ".join([*r["limitations"], r.get("error", "")])
            for r in results
        )
        + "\n",
    )
    inventory = [{key: value for key, value in r.items() if key != "details"} for r in results]
    js(run / "source-inventory.json", inventory)
    write(EVIDENCE / "source-inventory.yaml", yaml.safe_dump(inventory, sort_keys=False))
    write(run / "source-config-snapshot.yaml", yaml.safe_dump(config, sort_keys=False))
    write(
        run / "exit-codes.txt",
        "\n".join(
            f"{r['source_name']} {int(r['status'] != 'valid')} {r['status']}" for r in results
        )
        + f"\nprofile {int(any(r['status'] != 'valid' for r in results))}\n",
    )
    artifacts = list(inventory)
    if u["status"] == "valid":
        archive_member = f"{u['local_path']}!/{ud['archive_member']}"
        for media, local_path, size, digest in (
            ("csv_gzip", archive_member, ud["gzip_bytes"], ud["gzip_sha256"]),
            ("csv", archive_member.removesuffix(".gz"), ud["csv_bytes"], ud["csv_sha256"]),
        ):
            artifacts.append(
                {
                    **inventory[0],
                    "artifact_type": media,
                    "local_path": local_path,
                    "file_size_bytes": size,
                    "raw_sha256": digest,
                    "path_kind": "virtual archive member",
                }
            )
    for row in kd.get("manifest", []):
        for kind in ("image", "label"):
            if row[f"{kind}_path"] is None:
                continue
            artifacts.append(
                {
                    **inventory[3],
                    "artifact_type": kind,
                    "local_path": f"{k['local_path']}/{row[f'{kind}_path']}",
                    "file_size_bytes": row[f"{kind}_bytes"],
                    "raw_sha256": row[f"{kind}_sha256"],
                    "file_count": 1,
                    "logical_row_count": 1 if kind == "image" else UNKNOWN,
                }
            )
    js(ROOT / "data/manifests/source-manifest.json", artifacts)
    for folder in (run, ROOT / "outputs/reports"):
        js(folder / "source-profile.json", results)
        save_csv(folder / "source-profile.csv", results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default=datetime.now(UTC).strftime("phase4-%Y%m%dT%H%M%S%fZ"))
    parser.add_argument("--catalogue", action="store_true")
    parser.add_argument("--from-run", help="Reprofile the verified bytes of a previous run")
    args = parser.parse_args()
    config = yaml.load(CONFIG.read_text(encoding="utf-8"), Loader=UniqueLoader)
    validate(config)
    if args.catalogue:
        catalogue = (ROOT / "docs/catalogue.md").read_text(encoding="utf-8")
        if any(name not in catalogue or url not in catalogue for name, url in URLS.items()):
            raise ValueError("Catalogue lacks source IDs or official URLs")
        print("Catalogue and source metadata validated")
        return 0
    if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", args.run_id):
        raise ValueError("Invalid profile run ID")
    previous = {}
    if args.from_run:
        if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", args.from_run):
            raise ValueError("Invalid previous run ID")
        prior_file = EVIDENCE / "profile-run" / args.from_run / "source-inventory.json"
        previous = {item["source_name"]: item for item in json.loads(prior_file.read_text("utf-8"))}
        if set(previous) != set(config["sources"]):
            raise ValueError("The previous source inventory is incomplete")
    run = EVIDENCE / "profile-run" / args.run_id
    cache = CACHE / args.run_id
    run.mkdir(parents=True, exist_ok=False)
    cache.mkdir(parents=True, exist_ok=False)
    git = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    revision = git.stdout.strip() if git.returncode == 0 else "unborn HEAD"
    command = f".venv/Scripts/python.exe scripts/profile_sources.py --run-id {args.run_id}"
    if args.from_run:
        command += f" --from-run {args.from_run}"
    write(
        run / "commands.txt",
        f"{now()} | {revision} | {command}\n",
    )
    results = []
    for name, source in config["sources"].items():
        result = process(name, source, cache, previous.get(name))
        result["profile_run_id"] = args.run_id
        results.append(result)
        print(
            name, result["status"], result["logical_row_count"], result.get("error", ""), flush=True
        )
    evidence(run, results, config)
    return int(any(r["status"] != "valid" for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
