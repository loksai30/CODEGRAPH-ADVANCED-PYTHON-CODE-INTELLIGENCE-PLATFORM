import stat
import zipfile

import pytest

from codegraph.ingestion.archive_validator import extract_zip


def test_zip_slip_is_rejected(tmp_path) -> None:
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("../escaped.py", "not written")
    with pytest.raises(ValueError, match="Unsafe archive path"):
        extract_zip(archive, tmp_path / "out")


def test_valid_zip_extracts_to_clean_destination(tmp_path) -> None:
    archive = tmp_path / "good.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("project/main.py", "def main(): pass")
    root = extract_zip(archive, tmp_path / "out")
    assert (root / "project/main.py").read_text() == "def main(): pass"


def test_nonempty_destination_is_rejected(tmp_path) -> None:
    archive = tmp_path / "good.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("main.py", "x=1")
    out = tmp_path / "out"
    out.mkdir()
    (out / "existing").touch()
    with pytest.raises(ValueError, match="destination"):
        extract_zip(archive, out)


def test_invalid_archive_is_reported(tmp_path) -> None:
    archive = tmp_path / "invalid.zip"
    archive.write_bytes(b"not a zip archive")
    with pytest.raises(ValueError, match="ZIP archive"):
        extract_zip(archive, tmp_path / "out")


def test_symlink_member_is_rejected_and_partial_output_removed(tmp_path) -> None:
    archive = tmp_path / "symlink.zip"
    info = zipfile.ZipInfo("project/link.py")
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("project/first.py", "x = 1")
        bundle.writestr(info, "target.py")
    destination = tmp_path / "out"
    with pytest.raises(ValueError, match="Symbolic links"):
        extract_zip(archive, destination)
    assert not destination.exists()
