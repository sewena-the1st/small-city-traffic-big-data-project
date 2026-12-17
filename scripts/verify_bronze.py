"""Independently verify Bronze contracts, bytes and logical counts."""

import argparse
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

from ingest_bronze import ROOT, Store, ValidationError, settings, verify_snapshot


def snapshots(store, source_id):
    parent = store.source(source_id)
    if not store.exists(parent):
        return []
    if isinstance(parent, Path):
        return sorted(
            p.name.removeprefix("snapshot=")
            for p in parent.iterdir()
            if re.fullmatch(r"snapshot=[a-f0-9]{64}", p.name)
        )
    listing = store.hdfs("-ls", "-C", parent).stdout.decode("utf-8")
    match = re.compile(re.escape(parent) + r"/snapshot=([a-f0-9]{64})")
    return sorted(group[1] for line in listing.splitlines() if (group := match.fullmatch(line)))


def audit(store, config):
    foreign = (
        subprocess.run(
            ["git", "ls-files", "-z", "--", "data/local", "data/restricted"],
            cwd=ROOT,
            capture_output=True,
            check=True,
        )
        .stdout.decode()
        .split("\0")
    )
    if any(path and not path.endswith("/.gitkeep") for path in foreign):
        raise ValidationError("Tracked private or staging files")
    ignored = subprocess.run(
        [
            "git",
            "check-ignore",
            "data/local/ingestion/probe.bin",
            "data/restricted/kitti/images/probe.png",
        ],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if ignored.returncode or len(ignored.stdout.splitlines()) != 2:
        raise ValidationError("Staging and restricted roots must be ignored")
    checked = 0
    for name, spec in config["sources"].items():
        for sha in snapshots(store, name):
            with tempfile.TemporaryDirectory(prefix="audit-", dir=store.base) as folder:
                verify_snapshot(
                    store,
                    store.snapshot(name, sha),
                    name,
                    spec,
                    Path(folder),
                    location=store.snapshot(name, sha),
                )
            checked += 1
    if checked == 0:
        raise ValidationError("No committed Bronze snapshots to audit")
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source")
    mode.add_argument("--manifest")
    mode.add_argument("--audit", action="store_true")
    parser.add_argument("--config", type=Path, default=ROOT / "configs/ingestion.yaml")
    args = parser.parse_args()
    run = "verify-" + uuid.uuid4().hex
    try:
        config, sources = settings(args.config)
        store = Store(config)
        if args.audit:
            print(run, "VERIFIED", audit(store, config), "snapshots")
            return 0
        source_id = args.source
        if args.manifest:
            pattern = r"(?:hdfs://namenode:8020|local:)?/data/bronze/([A-Za-z0-9_]+)/snapshot=([a-f0-9]{64})/manifest\.json"
            match = re.fullmatch(pattern, args.manifest)
            if not match:
                raise ValidationError("Expected a Bronze manifest URI")
            if args.manifest.startswith(("hdfs:", "local:")) and not args.manifest.startswith(
                "hdfs:" if store.backend == "hdfs" else "local:"
            ):
                raise ValidationError("Manifest URI backend differs from configuration")
            source_id, sha = match.groups()
            hashes = [sha]
        else:
            if source_id not in config["sources"]:
                raise ValidationError("Unknown source")
            hashes = snapshots(store, source_id)
        spec = config["sources"][source_id]
        if not hashes:
            print(run, "BLOCKED", "No committed snapshot")
            return 2
        for sha in hashes:
            snapshot = store.snapshot(source_id, sha)
            with tempfile.TemporaryDirectory(prefix="verify-", dir=store.base) as folder:
                manifest, _ = verify_snapshot(
                    store,
                    snapshot,
                    source_id,
                    spec,
                    Path(folder),
                    sources[spec["catalogue_id"]],
                    location=snapshot,
                )
            uri = manifest["storage_uri"].rsplit("/raw/", 1)[0] + "/manifest.json"
            print(run, "VERIFIED", uri, manifest["sha256"], manifest["logical_record_count"])
        return 0
    except (
        ValidationError,
        ValueError,
        KeyError,
        TypeError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        print(
            run,
            "FAILED",
            str(error) if isinstance(error, ValidationError) else type(error).__name__,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
