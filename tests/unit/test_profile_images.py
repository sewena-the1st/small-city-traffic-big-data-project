"""Synthetic test fixtures only. These files are never source evidence."""

import pytest
import yaml
from PIL import Image

from scripts import profile_images as p


@pytest.fixture
def setup(tmp_path):
    repo = tmp_path.resolve()
    root = repo / p.BASE
    for folder in ("images", "labels"):
        (root / folder).mkdir(parents=True)
    config = yaml.safe_load(p.CONFIG.read_text(encoding="utf-8"))
    source = config["image_sources"]["kitti_object_detection"]
    source["authorization"]["status"] = "authorized"
    source["redistribution"]["manifest_allowed"] = "authorized"
    return repo, root, config


def image(path):
    Image.new("RGB", (3, 2), (4, 5, 6)).save(path, format="PNG")


def test_valid_pair_hash_dimensions_and_contract(setup):
    repo, root, config = setup
    asset = root / "images/000001.png"
    image(asset)
    label = root / "labels/000001.txt"
    label.write_text("synthetic fixture", encoding="utf-8")
    result = p.profile(repo, config, "test")
    row = result["rows"][0]
    assert result["status"] == "VERIFIED_LOCAL"
    assert result["paired_count"] == 1
    assert (row["width"], row["height"], row["format"]) == (3, 2, "PNG")
    assert (
        row["image_sha256"]
        == p.hash_file(asset)
        == p.profile(repo, config, "again")["rows"][0]["image_sha256"]
    )
    assert row["label_sha256"] == p.hash_file(label)
    p.validate_rows(result["rows"], yaml.safe_load(p.CONTRACT.read_text())["fields"])


def test_missing_pair(setup):
    repo, root, config = setup
    image(root / "images/000001.png")
    (root / "labels/000002.txt").touch()
    result = p.profile(repo, config, "test")
    assert result["status"] == "PENDING"
    assert result["missing_labels"] == ["000001"]
    assert result["missing_images"] == ["000002"]
    assert result["rows"][0]["controlled_label_path"] is None
    assert result["rows"][0]["label_sha256"] is None


def test_unreadable_and_unsupported(setup):
    repo, root, config = setup
    (root / "images/bad.png").write_text("synthetic corrupt image")
    image(root / "images/ignored.jpg")
    result = p.profile(repo, config, "test")
    assert result["image_count"] == 1
    assert result["errors"][0]["image_id"] == "bad"
    assert result["status"] == "PENDING"


def test_duplicate_id(setup):
    repo, root, config = setup
    image(root / "images/duplicate.png")
    image(root / "images/duplicate.jpg")
    config["image_sources"]["kitti_object_detection"]["image_formats"][".jpg"] = "JPEG"
    with pytest.raises(ValueError, match="Duplicate"):
        p.profile(repo, config, "test")


@pytest.mark.parametrize("path", ["data/restricted/kitti/../other", "data/restricted/other"])
def test_traversal_or_unapproved_root(setup, path):
    repo, root, config = setup
    with pytest.raises(ValueError):
        p.profile(repo, config, "test", path)


def test_escaping_link(setup):
    repo, root, config = setup
    target = repo / "external.png"
    image(target)
    link = root / "images/escape.png"
    try:
        link.symlink_to(target)
    except OSError:
        # Windows can restrict symlink creation. A directory junction checks
        # the same escape through the directory containment guard.
        import subprocess

        outside = repo / "outside"
        outside.mkdir()
        image(outside / "escape.png")
        link_dir = root / "images"
        link_dir.rmdir()
        subprocess.run(
            ["cmd.exe", "/c", "mklink", "/J", str(link_dir), str(outside)],
            check=True,
            capture_output=True,
        )
    assert p.profile(repo, config, "test")["image_count"] == 0


def test_empty_root_and_no_authorization(setup, monkeypatch):
    repo, root, config = setup
    assert p.profile(repo, config, "test")["status"] == "BLOCKED"
    image(root / "images/000001.png")
    config["image_sources"]["kitti_object_detection"]["authorization"]["status"] = "pending"

    def forbidden(*args):
        pytest.fail("Unauthorized files must not be enumerated")

    monkeypatch.setattr(p, "scan", forbidden)
    result = p.profile(repo, config, "test")
    assert result["image_count"] == 0 and result["rows"] == []
    assert result["status"] == "BLOCKED"


def test_approved_equivalent(setup):
    repo, root, config = setup
    equivalent = repo / "data/restricted/fixture"
    for folder in ("images", "labels"):
        (equivalent / folder).mkdir(parents=True)
    image(equivalent / "images/001.png")
    (equivalent / "labels/001.txt").touch()
    (repo / "synthetic-approval.md").write_text("synthetic approval fixture")
    config["image_sources"]["kitti_object_detection"]["equivalent"] = dict(
        approval_status="approved",
        approval_evidence="synthetic-approval.md",
        source="Synthetic fixture",
        controlled_root="data/restricted/fixture",
        official_url="https://example.org/",
        license="synthetic test only",
        license_reference="https://example.org/terms",
        split="training",
        authorization_status="authorized",
        manifest_allowed="authorized",
        image_formats={".png": "PNG"},
        label_extension=".txt",
    )
    result = p.profile(repo, config, "test", equivalent)
    assert result["status"] == "VERIFIED_EQUIVALENT" and result["paired_count"] == 1
