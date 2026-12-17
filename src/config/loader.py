"""Validate the local platform configuration without accessing services."""

from dataclasses import dataclass
from pathlib import Path
from re import fullmatch
from typing import Any

import yaml


class ConfigurationError(ValueError):
    """A configuration document is missing or violates its schema."""


class _UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        self.flatten_mapping(node)
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ConfigurationError("YAML mapping keys must be strings")
            if key in result:
                raise ConfigurationError(f"duplicate YAML key: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


@dataclass(frozen=True, slots=True)
class PortBinding:
    service: str
    host_ip: str
    published: int
    target: int


@dataclass(frozen=True, slots=True)
class HdfsConfiguration:
    datanodes: tuple[str, ...]
    replication: int


@dataclass(frozen=True, slots=True)
class PlatformConfiguration:
    project_name: str
    platform: str
    services: tuple[str, ...]
    hdfs: HdfsConfiguration
    bindings: tuple[PortBinding, ...]


def _mapping(value: Any, label: str, expected: set[str] | None = None) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigurationError(f"{label} must be a mapping")
    if expected is not None:
        missing = expected - value.keys()
        unknown = value.keys() - expected
        if missing:
            raise ConfigurationError(f"{label} missing required keys: {', '.join(sorted(missing))}")
        if unknown:
            raise ConfigurationError(f"{label} unknown keys: {', '.join(sorted(unknown))}")
    return value


def _read(path: Path) -> Any:
    try:
        with path.open(encoding="utf-8") as stream:
            return yaml.load(stream, Loader=_UniqueKeyLoader)
    except (OSError, UnicodeError, yaml.YAMLError, ConfigurationError) as exc:
        raise ConfigurationError(f"{path.name}: {exc}") from exc


def _names(value: Any, label: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise ConfigurationError(f"{label} must be a nonempty list of service names")
    for name in value:
        if not isinstance(name, str) or not fullmatch(r"[a-z][a-z0-9-]*", name):
            raise ConfigurationError(f"{label} contains an invalid service name")
    if len(set(value)) != len(value):
        raise ConfigurationError(f"{label} contains duplicate service names")
    return tuple(value)


def _port(value: Any, label: str) -> int:
    if type(value) is not int or not 1 <= value <= 65535:
        raise ConfigurationError(f"{label} must be an integer port in 1..65535")
    return value


def load_configuration(directory: Path) -> PlatformConfiguration:
    """Load environment.yaml and ports.yaml from the supplied directory."""
    environment = _mapping(
        _read(directory / "environment.yaml"),
        "environment.yaml",
        {"project_name", "platform", "services", "hdfs"},
    )
    project_name = environment["project_name"]
    if not isinstance(project_name, str) or not fullmatch(r"[a-z0-9][a-z0-9_-]*", project_name):
        raise ConfigurationError("project_name must be a valid Compose project name")
    if environment["platform"] != "linux/amd64":
        raise ConfigurationError("platform must be linux/amd64")
    services = _names(environment["services"], "services")
    hdfs = _mapping(environment["hdfs"], "hdfs", {"datanodes", "replication"})
    datanodes = _names(hdfs["datanodes"], "hdfs.datanodes")
    if not set(datanodes) <= set(services):
        raise ConfigurationError("hdfs.datanodes must name declared services")
    replication = hdfs["replication"]
    if type(replication) is not int or not 1 <= replication <= len(datanodes):
        raise ConfigurationError("hdfs.replication must be between 1 and the DataNode count")

    ports = _mapping(_read(directory / "ports.yaml"), "ports.yaml", {"bindings"})
    bindings = []
    published_ports = set()
    for service, value in _mapping(ports["bindings"], "bindings").items():
        if service not in services:
            raise ConfigurationError(f"binding names an undeclared service: {service!r}")
        binding = _mapping(value, service, {"host_ip", "published", "target"})
        if binding["host_ip"] != "127.0.0.1":
            raise ConfigurationError(f"{service}.host_ip must be loopback 127.0.0.1")
        published = _port(binding["published"], f"{service}.published")
        if published in published_ports:
            raise ConfigurationError(f"duplicate published port: {published}")
        published_ports.add(published)
        bindings.append(
            PortBinding(service, binding["host_ip"], published, _port(binding["target"], service))
        )

    return PlatformConfiguration(
        project_name,
        environment["platform"],
        services,
        HdfsConfiguration(datanodes, replication),
        tuple(bindings),
    )

