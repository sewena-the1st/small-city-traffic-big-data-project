"""Local synthetic path and origin policy cases."""

import os
import subprocess

import pytest

from scripts import ingest_bronze as bronze


@pytest.mark.parametrize(
    "name", ["../escape", "..\\escape", "C:stream", "/root", "file.png:stream"]
)
def test_unsafe_filename(tmp_path, name):
    with pytest.raises(bronze.ValidationError):
        bronze.child(tmp_path.resolve(), name)
    assert not list(tmp_path.iterdir())


def test_reparse_escape(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    origin = tmp_path / "base"
    origin.mkdir()
    link = origin / "escape"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        subprocess.run(
            ["cmd.exe", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            check=True,
        )
    with pytest.raises(bronze.ValidationError):
        bronze.child(origin.resolve(), "escape")


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/archive",
        "http://archive.ics.uci.edu/a",
        "https://user:pass@archive.ics.uci.edu/a",
        "https://archive.ics.uci.edu/a?secret=1",
    ],
)
def test_untrusted_origin(url):
    with pytest.raises(bronze.ValidationError):
        bronze.trusted_url(url)
