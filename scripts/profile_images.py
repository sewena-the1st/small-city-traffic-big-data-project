"""Profile user-authorized image files locally and publish metadata only."""

import argparse
import csv
import hashlib
import io
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/image_sources.yaml"
CONTRACT = ROOT / "contracts/road_image_manifest_v1.yaml"
BASE = "data/restricted/kitti"
OFFICIAL = "https://www.cvlibs.net/datasets/kitti/eval_object.php"
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
DIGEST = re.compile(r"[a-f0-9]{64}")
BLOCKED = 2


def controlled_path(base, value):
    path = Path(value)
    if ".." in path.parts:
        raise ValueError("Parent traversal is forbidden")
    path = (base / path).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError("Path escapes its controlled root")
    return path


def select_source(repo, config, requested_root):
    source = config["image_sources"]["kitti_object_detection"]
    if config["schema_version"] != 1 or source["official_url"] != OFFICIAL:
        raise ValueError("Unexpected image source configuration")
    root = controlled_path(repo, requested_root or source["controlled_root"])
    kitti = repo / BASE
    if root == kitti and source["controlled_root"] == BASE:
        authorization = source["authorization"]
        allowed = (
            authorization["source"] == "official_registration"
            and authorization["status"] == "authorized"
            and authorization["credentials_stored_in_repository"] is False
            and source["redistribution"]["manifest_allowed"] == "authorized"
        )
        if source["image_root"] != f"{BASE}/images":
            raise ValueError("Invalid KITTI image root")
        if source["label_root"] != f"{BASE}/labels":
            raise ValueError("Invalid KITTI label root")
        return root, source, allowed, "VERIFIED_LOCAL"
    equivalent = source["equivalent"]
    if equivalent["approval_status"] != "approved" or not equivalent.get("controlled_root"):
        raise ValueError("Root is outside KITTI and has no explicitly approved equivalent")
    if (
        not root.is_relative_to(repo / "data/restricted")
        or root == repo / "data/restricted"
        or root.is_relative_to(kitti)
        or root != controlled_path(repo, equivalent["controlled_root"])
    ):
        raise ValueError("Invalid approved equivalent root")
    approval = controlled_path(repo, equivalent["approval_evidence"])
    if not approval.is_file() or approval.stat().st_size == 0:
        raise ValueError("Written instructor approval evidence is missing")
    for key in ("source", "official_url", "license", "license_reference", "split"):
        if not isinstance(equivalent.get(key), str) or not equivalent[key].strip():
            raise ValueError(f"Approved equivalent metadata is missing {key}")
    if not equivalent["official_url"].startswith("https://"):
        raise ValueError("Equivalent official URL must use HTTPS")
    allowed = (
        equivalent.get("authorization_status") == "authorized"
        and equivalent.get("manifest_allowed") == "authorized"
    )
    return root, equivalent, allowed, "VERIFIED_EQUIVALENT"


def enumerate_assets(root, folder, extensions):
    directory = root / folder
    if directory.is_symlink() or directory.resolve() != directory:
        return {}
    assets = {}
    paths = set()
    if not directory.is_dir():
        return assets
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in extensions or path.is_symlink():
            continue
        resolved = path.resolve()
        if not resolved.is_relative_to(root) or not resolved.is_file():
            continue
        key = path.stem.casefold()
        normalized = str(resolved).casefold()
        if key in assets or normalized in paths:
            raise ValueError(f"Duplicate image/label ID or path in {folder}")
        assets[key] = resolved
        paths.add(normalized)
    return assets


def hash_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def scan(root, repo, source, run_id, verified_status):
    formats = source["image_formats"]
    if not formats or not all(key.startswith(".") for key in formats):
        raise ValueError("Expected configured image formats")
    images = enumerate_assets(root, "images", formats)
    labels = enumerate_assets(root, "labels", {source["label_extension"]})
    rows, errors = [], []
    for asset, path in images.items():
        label = labels.get(asset)
        try:
            with Image.open(path) as image:
                image.load()
                width, height, fmt = image.width, image.height, image.format
            if fmt != formats[path.suffix.lower()]:
                raise ValueError("Extension and decoded format disagree")
            rows.append(
                dict(
                    image_id=asset,
                    controlled_image_path=path.relative_to(repo).as_posix(),
                    controlled_label_path=label.relative_to(repo).as_posix() if label else None,
                    file_size_bytes=path.stat().st_size,
                    format=fmt,
                    width=width,
                    height=height,
                    image_sha256=hash_file(path),
                    label_sha256=hash_file(label) if label else None,
                    origin=source["official_url"],
                    split=source["split"],
                    image_available=True,
                    label_available=bool(label),
                    license_reference=source["license_reference"],
                    access_status=verified_status,
                    profile_run_id=run_id,
                )
            )
        except (OSError, ValueError, Image.DecompressionBombError):
            errors.append({"image_id": asset, "reason": "Decode, format or integrity read failed"})
    missing_labels = sorted(images.keys() - labels.keys())
    missing_images = sorted(labels.keys() - images.keys())
    pairs = sum(row["label_available"] for row in rows)
    status = (
        "BLOCKED"
        if not images and not labels
        else "PENDING"
        if errors or missing_images or missing_labels or not pairs
        else verified_status
    )
    for row in rows:
        row["access_status"] = status
    return dict(
        status=status,
        image_count=len(images),
        label_count=len(labels),
        paired_count=pairs,
        missing_images=missing_images,
        missing_labels=missing_labels,
        errors=errors,
        rows=rows,
    )


def profile(repo, config, run_id, requested_root=None):
    root, source, allowed, verified_status = select_source(repo, config, requested_root)
    if not allowed:
        return dict(
            status="BLOCKED",
            image_count=0,
            label_count=0,
            paired_count=0,
            missing_images=[],
            missing_labels=[],
            errors=[],
            rows=[],
            blocker="No recorded authorization to read assets and publish metadata.",
        )
    result = scan(root, repo, source, run_id, verified_status)
    if result["status"] == "BLOCKED":
        result["blocker"] = "Controlled directories contain no authorized image or label files."
    return result


def validate_rows(rows, fields):
    ids, paths = set(), set()
    for row in rows:
        if set(row) != set(fields):
            raise ValueError("Manifest fields do not match the contract")
        for key, kind in fields.items():
            value = row[key]
            if value is None and kind.endswith("_nullable"):
                continue
            kind = kind.removesuffix("_nullable")
            if kind == "string" and (not isinstance(value, str) or not value):
                raise ValueError(f"Invalid manifest string {key}")
            if kind == "int64" and (type(value) is not int or value <= 0):
                raise ValueError(f"Invalid manifest integer {key}")
            if kind == "sha256" and (not isinstance(value, str) or not DIGEST.fullmatch(value)):
                raise ValueError(f"Invalid manifest hash {key}")
            if kind == "boolean" and type(value) is not bool:
                raise ValueError(f"Invalid manifest availability {key}")
        if row["image_id"] in ids:
            raise ValueError("Duplicate manifest image ID")
        ids.add(row["image_id"])
        if any(
            row["label_available"] != bool(row[key])
            for key in ("controlled_label_path", "label_sha256")
        ):
            raise ValueError("Inconsistent label availability")
        for key in ("controlled_image_path", "controlled_label_path"):
            if row[key] is None:
                continue
            path = Path(row[key])
            normalized = row[key].casefold()
            if (
                path.is_absolute()
                or ".." in path.parts
                or not path.is_relative_to("data/restricted")
                or normalized in paths
            ):
                raise ValueError("Duplicate or invalid controlled manifest path")
            paths.add(normalized)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)


def publish(result, run, run_id, fields):
    rows = result.pop("rows")
    validate_rows(rows, fields)
    meta = dict(
        result,
        profile_run_id=run_id,
        manifest_row_count=len(rows),
        utc=datetime.now(UTC).isoformat(),
        manifest_fields=fields,
    )
    manifest = json.dumps(rows, indent=2) + "\n"
    metadata = json.dumps(meta, indent=2) + "\n"
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(fields))
    writer.writeheader()
    writer.writerows(rows)
    summary = buffer.getvalue()
    manifest_path = run / "road_image_manifest_v1.json"
    write(manifest_path, manifest)
    validate_rows(json.loads(manifest_path.read_text(encoding="utf-8")), fields)
    write(run / "road-image-profile.json", metadata)
    write(run / "road-image-profile.csv", summary)
    write(ROOT / "data/manifests/road_image_manifest_v1.json", manifest)
    write(ROOT / "outputs/reports/road-image-profile.json", metadata)
    write(ROOT / "outputs/reports/road-image-profile.csv", summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controlled-root")
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    if not RUN_ID.fullmatch(args.run_id):
        parser.error("Invalid run ID")
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    fields = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["fields"]
    run = ROOT / "evidence/AC01/kitti-access/profile-run" / args.run_id
    run.mkdir(parents=True, exist_ok=False)
    try:
        result = profile(ROOT, config, args.run_id, args.controlled_root)
        publish(result, run, args.run_id, fields)
    except (KeyError, TypeError, ValueError, OSError) as error:
        # Preserve the failure type without disclosing local paths.
        detail = str(error) if isinstance(error, ValueError) else type(error).__name__
        write(run / "exit.txt", f"PENDING exit=1 {detail}\n")
        print(f"PENDING: {detail}")
        return 1
    status = result["status"]
    code = BLOCKED if status == "BLOCKED" else 1 if status == "PENDING" else 0
    write(run / "exit.txt", f"{status} exit={code}\n")
    print(
        f"{status} images={result['image_count']} labels={result['label_count']} "
        f"pairs={result['paired_count']}"
    )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
