"""Deterministic validator tests. Field mutations are synthetic test data."""

import subprocess
from copy import deepcopy

import pytest
import yaml

from scripts import profile_sources as profile


@pytest.fixture
def config():
    return yaml.load(profile.CONFIG.read_text(encoding="utf-8"), Loader=profile.UniqueLoader)


def test_actual_config_and_query(config):
    profile.validate(config)
    api = config["sources"]["open_meteo_historical"]["acquisition"]["request_parameters"]
    assert api["start_date"] <= api["end_date"]
    assert api["timezone"] == "GMT"


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("schema_version",), 2),
        (("sources", "uci_metro_interstate", "official_url"), "https://example.org"),
        (("sources", "uci_metro_interstate", "license", "name"), ""),
        (("sources", "uci_metro_interstate", "fields"), ["fictional_segment"]),
        (
            ("sources", "uci_metro_interstate", "acquisition", "retrieval_utc"),
            "2024-01-01T12:00:00",
        ),
        (("sources", "uci_metro_interstate", "profiling", "raw_sha256"), "abc"),
        (("sources", "uci_metro_interstate", "expected", "timezone"), "UTC"),
        (("sources", "uci_metro_interstate", "profiling", "status"), "complete"),
        (("joins",), [{"sources": ["uci_metro_interstate", "open_meteo_historical"]}]),
        (("scale", "batch", "rule"), "copy rows"),
        (("sources", "open_meteo_historical", "acquisition", "request_parameters"), {}),
        (("sources", "kitti_object_detection", "license", "redistribution_allowed"), True),
    ],
)
def test_invalid_metadata(config, path, value):
    broken = deepcopy(config)
    current = broken
    for key in path[:-1]:
        current = current[key]
    current[path[-1]] = value
    with pytest.raises(ValueError):
        profile.validate(broken)


def test_duplicate_source_id():
    with pytest.raises(ValueError, match="Repeated YAML key"):
        yaml.load("sources:\n  synthetic: {}\n  synthetic: {}\n", Loader=profile.UniqueLoader)


def test_kitti_paths_are_ignored_and_no_tracked_kitti_bytes(config):
    kitti = config["sources"]["kitti_object_detection"]
    root = kitti["profiling"]["controlled_root"]
    paths = [f"{root}/image_2/synthetic.png", f"{root}/label_2/synthetic.txt"]
    result = subprocess.run(
        ["git", "check-ignore", *paths],
        cwd=profile.ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.splitlines() == paths
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=profile.ROOT, capture_output=True, text=True, check=True
    )
    tracked = result.stdout.split("\0")
    assert not any(
        path.startswith(("data/local/", "data/restricted/"))
        and not path.endswith(".gitkeep")
        or "/image_2/" in path
        or "/label_2/" in path
        for path in tracked
    )
