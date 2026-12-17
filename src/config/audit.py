"""Check Phase 2 files, exact locks, and the resolved Compose model."""

import json
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import yaml

from src.config.loader import ConfigurationError, PlatformConfiguration, load_configuration

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = (
    "traffic_hourly_v1",
    "traffic_features_v1",
    "road_image_manifest_v1",
    "traffic_window_metrics_v1",
)
REQUIRED = (
    "README.md",
    "compose.yaml",
    ".env.example",
    ".gitignore",
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "requirements.lock.txt",
    "configs/images.lock.yaml",
    "configs/environment.yaml",
    "configs/ports.yaml",
    "configs/sources.yaml",
    "configs/storage.yaml",
    "configs/quality.yaml",
    "configs/products.yaml",
    "configs/streaming.yaml",
    "configs/hadoop/core-site.xml",
    "configs/hadoop/hdfs-site.xml",
    "contracts/README.md",
    "scripts/platform.ps1",
    "tests/unit/test_config_loader.py",
    "flink-job/pom.xml",
    "flink-job/mvnw",
    "flink-job/mvnw.cmd",
    "flink-job/.mvn/wrapper/maven-wrapper.properties",
    "flink-job/README.md",
    "flink-job/src/main/java/com/smartcity/traffic/StreamingJob.java",
    "docs/architecture.md",
    "docs/requirements.md",
    "docs/decisions.md",
    "docs/environment.md",
    "docs/versions.md",
    "docs/catalogue.md",
    "docs/phase-status.md",
    "progress.md",
    "scripts/README.md",
    "src/streaming/flink/README.md",
    "notebooks/README.md",
    *(
        f"src/{package}__init__.py"
        for package in (
            "", "config/", "ingestion/", "quality/", "batch/", "streaming/",
            "streaming/producer/", "products/", "analytics/", "visualisation/",
        )
    ),
    *(
        f"tests/{suite}/__init__.py"
        for suite in ("unit", "integration", "data_quality", "streaming", "acceptance")
    ),
    *(
        f"{directory}/.gitkeep"
        for directory in (
            "data/manifests", "data/local", "data/restricted",
            "outputs/reports", "outputs/benchmarks",
        )
    ),
    *(f"contracts/{contract}.yaml" for contract in CONTRACTS),
    *(f"evidence/AC{number:02}/README.md" for number in range(1, 10)),
)
IMAGE = re.compile(r"docker\.io/[\w./-]+:\d+\.\d+\.\d+[\w.+-]*@sha256:[0-9a-f]{64}")
VERSION = r"\d+(?:\.\d+)+(?:[a-zA-Z0-9_.+-]*)"
PACKAGE = re.compile(rf"([\w.-]+)==({VERSION})(?: --hash=sha256:[0-9a-f]{{64}})?")
SECRET = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----"
    r"|(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"
    r"|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{30,})"
)
CREDENTIAL = re.compile(
    r"(?im)^\s*(?:-\s*)?(?:[\w-]+_)?"
    r"(?:password|passwd|secret|api[_-]?key|token)\s*[:=]\s*(\S+)"
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ConfigurationError(message)


def check_paths() -> None:
    missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
    require(not missing, f"Missing required files: {', '.join(missing)}")


def _yaml(path: str) -> dict:
    result = yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))
    require(isinstance(result, dict), f"{path} must contain a mapping")
    return result


def check_compose(services: dict, config: PlatformConfiguration, *, resolved: bool) -> None:
    require(set(services) == set(config.services), "Compose service names differ from environment")
    image_lock = _yaml("configs/images.lock.yaml")
    approved = image_lock["images"]
    require(image_lock["platform"] == config.platform, "Image lock platform differs from config")
    for name, image in approved.items():
        require(bool(IMAGE.fullmatch(image)), f"{name}: expected an exact image tag and digest")
    for name, section in services.items():
        image = section.get("image", "")
        require(image in approved.values(), f"{name}: image is missing from the exact image lock")
        require("build" not in section, f"{name}: unexpected Compose build context")
        require(section.get("platform") == config.platform, f"{name}: platform differs")
        require(set(section.get("networks", [])) == {"platform"}, f"{name}: unexpected networks")

    expected = {(b.service, b.host_ip, b.published, b.target) for b in config.bindings}
    if resolved:
        actual = set()
        for name, section in services.items():
            for port in section.get("ports", []):
                require(port.get("host_ip") == "127.0.0.1", f"{name}: non-loopback host port")
                require(port.get("protocol", "tcp") == "tcp", f"{name}: unexpected protocol")
                entry = (name, port["host_ip"], int(port["published"]), int(port["target"]))
                require(entry not in actual, f"{name}: duplicate published binding")
                actual.add(entry)
        require(actual == expected, "Published Compose ports differ from configs/ports.yaml")
    else:
        # The static check also sees services disabled by profiles.
        for name, section in services.items():
            for port in section.get("ports", []):
                require(
                    isinstance(port, str) and port.startswith("127.0.0.1:"),
                    f"{name}: publish ports using an explicit loopback binding",
                )

    xml = ElementTree.parse(ROOT / "configs/hadoop/hdfs-site.xml")
    replication = xml.findtext("./property[name='dfs.replication']/value")
    require(replication == str(config.hdfs.replication), "HDFS XML replication differs from config")


def _requirements(filename: str, *, hashed: bool) -> dict[str, str]:
    packages = {}
    for line in (ROOT / filename).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line in {
            "-r requirements.txt",
            "--only-binary=:all:",
            "--require-hashes",
        }:
            continue
        match = PACKAGE.fullmatch(line)
        require(
            match is not None and (" --hash=sha256:" in line) == hashed,
            f"{filename}: expected an exact {'hashed ' if hashed else ''}package pin",
        )
        name, version = match.groups()
        key = re.sub(r"[-_.]+", "-", name.lower())
        require(key not in packages, f"{filename}: duplicate package {key}")
        packages[key] = version
    require(bool(packages), f"{filename}: dependency declaration is empty")
    return packages


def check_dependencies() -> None:
    runtime = _requirements("requirements.txt", hashed=False)
    dev = _requirements("requirements-dev.txt", hashed=False)
    locked = _requirements("requirements.lock.txt", hashed=True)
    for name, version in (runtime | dev).items():
        require(locked.get(name) == version, f"Lock does not match {name}=={version}")

    pom = ElementTree.parse(ROOT / "flink-job/pom.xml")
    versions = pom.findall(".//{*}version")
    properties = {
        e.tag.split("}")[-1]: e.text for e in pom.getroot().findall("./{*}properties/*")
    }
    require(bool(versions), "Maven version declarations are missing")
    for element in versions:
        value = element.text or ""
        if value.startswith("${") and value.endswith("}"):
            value = properties.get(value[2:-1], "")
        require(
            bool(re.fullmatch(VERSION, value)) and "snapshot" not in value.lower(),
            "Maven contains a floating or malformed version",
        )
    wrapper = (ROOT / "flink-job/.mvn/wrapper/maven-wrapper.properties").read_text(
        encoding="utf-8"
    )
    require(
        bool(re.search(r"(?m)^distributionSha256Sum=[0-9a-f]{64}$", wrapper)),
        "Maven distribution checksum is missing",
    )
    distribution_pattern = rf"(?m)^distributionUrl=https://\S+/apache-maven-{VERSION}-bin\.zip$"
    require(
        bool(re.search(distribution_pattern, wrapper)),
        "Maven distribution must be an exact HTTPS release",
    )


def _git(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, capture_output=True, encoding="utf-8", check=False
    )


def check_secrets() -> None:
    ignored = (
        ".env",
        ".env.local",
        "data/local/download.bin",
        "data/restricted/image.png",
        "credentials/token.txt",
        "secrets/key.bin",
        "private-images/image.png",
        "outputs/reports/table.parquet",
        "checkpoints/state.bin",
    )
    for name in ignored:
        require(_git("check-ignore", "--no-index", name).returncode == 0, f"Not ignored: {name}")
    for name in (".env.example", "data/local/.gitkeep", "data/restricted/.gitkeep"):
        result = _git("check-ignore", "--no-index", name)
        require(result.returncode == 1, f"Must remain visible to Git: {name}")

    result = _git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    require(
        result.returncode == 0,
        f"Git could not enumerate project files: {result.stderr.strip()}",
    )
    for name in filter(None, result.stdout.split("\0")):
        path = ROOT / name
        if not path.is_file():
            continue
        require(path.resolve().is_relative_to(ROOT), f"Path escapes the repository: {name}")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeError:
            continue
        if "\0" in text:
            continue
        require(not SECRET.search(text), f"Possible private credential in {name}")
        if path.suffix not in {".yaml", ".yml", ".toml", ".json", ".properties"} and (
            path.name != ".env.example"
        ):
            continue
        for match in CREDENTIAL.finditer(text):
            value = match[1].strip("'\"")
            allowed = (
                value == ""
                or value in {"null", "None"}
                or value.startswith(("<", "${"))
            )
            require(allowed, f"Possible literal credential in {name}")


def main() -> int:
    try:
        mode = sys.argv[1]
        config = load_configuration(ROOT / "configs")
        if mode == "resolved":
            check_compose(json.load(sys.stdin)["services"], config, resolved=True)
        elif mode == "audit":
            check_paths()
            check_compose(_yaml("compose.yaml")["services"], config, resolved=False)
            check_dependencies()
            check_secrets()
        elif mode != "validate":
            raise ConfigurationError(f"Unknown configuration check: {mode}")
    except (
        ConfigurationError, OSError, ValueError, KeyError, TypeError, IndexError,
        ElementTree.ParseError, yaml.YAMLError,
    ) as exc:
        print(f"Phase 2 configuration error: {exc}", file=sys.stderr)
        return 1
    print(f"Phase 2 configuration {mode}: verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

