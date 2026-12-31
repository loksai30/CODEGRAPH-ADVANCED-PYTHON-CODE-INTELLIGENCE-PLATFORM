from __future__ import annotations

import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath

MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
MAX_EXTRACTED_BYTES = 100 * 1024 * 1024
MAX_MEMBERS = 5000
MAX_FILE_BYTES = 2 * 1024 * 1024


def extract_zip(archive: str | Path, destination: str | Path) -> Path:
    destination_path = Path(destination)
    if destination_path.is_symlink():
        raise ValueError("Extraction destination cannot be a symbolic link")
    target = destination_path.resolve()
    if target.exists():
        raise ValueError("Extraction destination must not already exist")
    target.mkdir(parents=True)
    try:
        return _extract_zip(archive, target)
    except ValueError:
        shutil.rmtree(target)
        raise
    except (OSError, RuntimeError, zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
        shutil.rmtree(target)
        raise ValueError(f"Unable to safely read ZIP archive: {exc}") from exc


def _extract_zip(archive: str | Path, destination: str | Path) -> Path:
    target = Path(destination).resolve()
    if not target.is_dir() or any(target.iterdir()):
        raise ValueError("Extraction destination must be empty")
    archive_path = Path(archive)
    if archive_path.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("ZIP archive exceeds the download size limit")
    total = 0
    with zipfile.ZipFile(archive_path) as bundle:
        members = bundle.infolist()
        if len(members) > MAX_MEMBERS:
            raise ValueError("ZIP archive contains too many entries")
        for info in members:
            name = info.filename.replace("\\", "/")
            path = PurePosixPath(name)
            mode = info.external_attr >> 16
            if (
                path.is_absolute()
                or ".." in path.parts
                or not path.parts
                or (path.parts and ":" in path.parts[0])
            ):
                raise ValueError(f"Unsafe archive path: {info.filename}")
            if stat.S_ISLNK(mode):
                raise ValueError(f"Symbolic links are not allowed: {info.filename}")
            file_type = stat.S_IFMT(mode)
            if not (info.is_dir() or file_type in {0, stat.S_IFREG}):
                raise ValueError(f"Unsupported archive file type: {info.filename}")
            if info.file_size > MAX_FILE_BYTES and name.endswith(".py"):
                raise ValueError(f"Python source exceeds size limit: {info.filename}")
            total += info.file_size
            if total > MAX_EXTRACTED_BYTES:
                raise ValueError("ZIP archive expands beyond the size limit")
        for info in members:
            if info.is_dir():
                continue
            relative = Path(*PurePosixPath(info.filename.replace("\\", "/")).parts)
            output = (target / relative).resolve()
            if target not in output.parents:
                raise ValueError(f"Archive path escapes extraction directory: {info.filename}")
            output.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(info) as source, output.open("xb") as sink:
                shutil.copyfileobj(source, sink, length=64 * 1024)
    return target
