from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest
import yaml

from src.config.loader import ConfigurationError, PortBinding, load_configuration


@pytest.fixture
def configs(tmp_path: Path) -> Path:
    directory = Path(__file__).resolve().parents[2] / "configs"
    for name in ("environment.yaml", "ports.yaml"):
        (tmp_path / name).write_bytes((directory / name).read_bytes())
    return tmp_path


def test_valid_configuration_is_immutable(configs: Path) -> None:
    result = load_configuration(configs)
    assert result.platform == "linux/amd64"
    assert result.hdfs.replication == 2
    assert PortBinding("namenode", "127.0.0.1", 9870, 9870) in result.bindings
    with pytest.raises(FrozenInstanceError):
        result.hdfs.replication = 3


@pytest.mark.parametrize(
    ("filename", "keys", "value", "message"),
    [
        ("environment.yaml", ("platform",), None, "missing required keys: platform"),
        ("ports.yaml", ("bindings", "namenode", "published"), 65536, "integer port"),
        ("ports.yaml", ("bindings", "namenode", "published"), True, "integer port"),
        ("environment.yaml", ("hdfs", "replication"), 4, "hdfs.replication"),
        ("environment.yaml", ("hdfs", "replication"), 0, "hdfs.replication"),
        ("ports.yaml", ("bindings", "namenode", "host_ip"), "0.0.0.0", "loopback"),
        ("environment.yaml", ("unused",), True, "unknown keys: unused"),
        ("ports.yaml", ("unused",), True, "unknown keys: unused"),
        ("environment.yaml", ("services",), [""], "invalid service name"),
    ],
)
def test_invalid_configuration(
    configs: Path, filename: str, keys: tuple[str, ...], value: object, message: str
) -> None:
    path = configs / filename
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    parent = config
    for key in keys[:-1]:
        parent = parent[key]
    if value is None:
        del parent[keys[-1]]
    else:
        parent[keys[-1]] = value
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(ConfigurationError, match=message):
        load_configuration(configs)


def test_duplicate_yaml_keys_are_rejected(configs: Path) -> None:
    path = configs / "ports.yaml"
    path.write_text("bindings: {}\nbindings: {}\n", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="duplicate YAML key: bindings"):
        load_configuration(configs)

