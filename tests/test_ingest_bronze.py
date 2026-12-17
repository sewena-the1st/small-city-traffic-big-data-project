"""Synthetic HTTP responses exercise the local Bronze transaction."""

import json
import os
from pathlib import Path

import pytest

from scripts import ingest_bronze as bronze


class Response:
    status_code = 200
    url = "https://archive-api.open-meteo.com/v1/archive"

    def __init__(self, body, *, media="application/json", length=None, interrupt=False):
        self.body = body
        self.headers = {"Content-Type": media}
        if length is not None:
            self.headers["Content-Length"] = str(length)
        self.interrupt = interrupt

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def iter_content(self, _):
        yield self.body
        if self.interrupt:
            raise bronze.requests.ConnectionError("Synthetic interrupted transfer")


@pytest.fixture
def setup(tmp_path):
    config, catalogue = bronze.settings(bronze.ROOT / "configs/ingestion.yaml")
    config["backend"] = "local"
    config["max_attempts"] = 1
    source = catalogue["open_meteo_historical"]
    query = source["acquisition"]["request_parameters"]
    hours = [
        f"{day}T{hour:02d}:00"
        for day in ("2018-06-01", "2018-06-02", "2018-06-03")
        for hour in range(24)
    ]
    assert query["start_date"] == "2018-06-01" and query["end_date"] == "2018-06-03"
    body = json.dumps(
        {
            "timezone": "GMT",
            "utc_offset_seconds": 0,
            "hourly_units": {"time": "iso8601", "temperature_2m": "°C", "precipitation": "mm"},
            "hourly": {"time": hours, "temperature_2m": [1.0] * 72, "precipitation": [None] * 72},
        }
    ).encode()

    def apply(name, response=None):
        if response is None:
            response = Response(body)
        return bronze.ingest(
            config, source, "open_meteo", name, repo=tmp_path, get=lambda *args, **kwargs: response
        )

    return tmp_path, body, apply


def manifests(root):
    return sorted(root.rglob("manifest.json"))


def save(name, data):
    output = os.environ.get("PHASE5_FIXTURE_EVIDENCE")
    if output:
        bronze.atom_json(Path(output) / name, {"synthetic_fixture": True, **data})


def test_interrupted_no_manifest(setup):
    root, body, apply = setup
    run = apply("interrupted", Response(body[:5], interrupt=True))
    assert run["final_status"] == "FAILED"
    assert not manifests(root)
    save(
        "interrupted-download.json", {"run": run, "committed_manifest_count": len(manifests(root))}
    )


def test_one_byte_corruption(setup, monkeypatch):
    root, _, apply = setup
    original = bronze.digest

    def corrupt(path):
        if path.name == "archive-response.json":
            data = bytearray(path.read_bytes())
            data[-1] ^= 1
            path.write_bytes(data)
        return original(path)

    monkeypatch.setattr(bronze, "digest", corrupt)
    run = apply("corrupt")
    assert run["received_sha256"] != run["temporary_reread_sha256"]
    assert run["final_status"] == "FAILED"
    assert not manifests(root)
    save("corrupt-file.json", {"run": run, "committed_manifest_count": len(manifests(root))})


def test_format_and_length(setup):
    root, body, apply = setup
    invalid = [
        Response(b"<html>fixture</html>", media="text/html"),
        Response(b""),
        Response(body, length=len(body) + 1),
    ]
    runs = [apply(f"bad-{i}", response) for i, response in enumerate(invalid)]
    assert all(run["final_status"] == "FAILED" for run in runs)
    assert "length" in runs[-1]["error"].lower()
    assert not manifests(root)
    save("format-and-size-validation.json", {"runs": runs, "committed_manifest_count": 0})


def test_duplicate_and_collision(setup):
    root, _, apply = setup
    first, second = apply("first"), apply("second")
    assert first["final_status"] == "COMMITTED"
    assert second["final_status"] == "REUSED_IDENTICAL_CONTENT"
    assert first["committed_sha256"] == second["committed_sha256"]
    assert first["logical_record_count"] == second["logical_record_count"] == 72
    paths = manifests(root)
    assert len(paths) == 1
    assert len(list((paths[0].parent / "acquisition-attempts").glob("*.json"))) == 2
    manifest = json.loads(paths[0].read_text(encoding="utf-8"))
    manifest["source_version"] = "Deliberate synthetic collision"
    paths[0].write_text(json.dumps(manifest), encoding="utf-8")
    before = paths[0].read_bytes()
    third = apply("collision")
    assert third["final_status"] == "FAILED"
    assert third["error_class"] == "CollisionError"
    assert paths[0].read_bytes() == before
    save(
        "reuse-and-collision.json",
        {
            "first": first,
            "second": second,
            "collision": third,
            "committed_manifest_count": len(paths),
        },
    )


def test_after_publish_failure_rolls_back(setup, monkeypatch):
    root, _, apply = setup
    original = bronze.verify_snapshot

    def fail_readback(store, snapshot, *args, **kwargs):
        if snapshot.name.startswith("snapshot="):
            raise bronze.ValidationError("Synthetic committed read-back failure")
        return original(store, snapshot, *args, **kwargs)

    monkeypatch.setattr(bronze, "verify_snapshot", fail_readback)
    assert apply("rollback")["final_status"] == "FAILED"
    assert not manifests(root)
