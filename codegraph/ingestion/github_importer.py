from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024
ALLOWED_HOSTS = {"github.com", "api.github.com", "codeload.github.com"}


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        parsed = urllib.parse.urlparse(new_url)
        if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
            raise urllib.error.HTTPError(
                new_url, code, "Redirect host is not allowed", headers, None
            )
        return super().redirect_request(request, response, code, message, headers, new_url)


@dataclass(frozen=True)
class RepositoryMetadata:
    owner: str
    name: str
    description: str
    default_branch: str
    commit: str


def parse_repository_url(url: str) -> tuple[str, str]:
    parsed = urllib.parse.urlparse(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.port
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Only https://github.com/{owner}/{repository} URLs are accepted")
    pieces = [piece for piece in parsed.path.split("/") if piece]
    if len(pieces) != 2 or any(piece in {".", ".."} for piece in pieces):
        raise ValueError("Expected a GitHub owner/repository URL")
    repo = pieces[1][:-4] if pieces[1].endswith(".git") else pieces[1]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", pieces[0]) or not re.fullmatch(
        r"[A-Za-z0-9_.-]+", repo
    ):
        raise ValueError("Invalid owner or repository name")
    return pieces[0], repo


def _read(url: str, *, limit: int = MAX_DOWNLOAD_BYTES) -> bytes:
    opener = urllib.request.build_opener(_SafeRedirect)
    request = urllib.request.Request(url, headers={"User-Agent": "CodeGraph/0.1"})
    with opener.open(request, timeout=15) as response:
        if response.status != 200:
            raise OSError(f"GitHub returned HTTP {response.status}")
        if response.headers.get("Content-Length"):
            if int(response.headers["Content-Length"]) > limit:
                raise ValueError("GitHub response exceeds the download limit")
        content = bytes(response.read(limit + 1))
    if len(content) > limit:
        raise ValueError("GitHub response exceeds the download limit")
    return content


def import_repository(url: str, destination: str | Path) -> tuple[RepositoryMetadata, Path]:
    owner, name = parse_repository_url(url)
    metadata_bytes = _read(f"https://api.github.com/repos/{owner}/{name}", limit=2 * 1024 * 1024)
    data = json.loads(metadata_bytes)
    branch = data.get("default_branch")
    if not branch:
        raise ValueError("GitHub repository has no default branch")
    commit_data = json.loads(
        _read(
            f"https://api.github.com/repos/{owner}/{name}/commits/"
            f"{urllib.parse.quote(branch, safe='')}",
            limit=2 * 1024 * 1024,
        )
    )
    commit = commit_data.get("sha", "")
    if not re.fullmatch(r"[a-fA-F0-9]{40,64}", commit):
        raise ValueError("GitHub did not return a valid commit SHA")
    archive_url = (
        f"https://codeload.github.com/{owner}/{name}/zip/{urllib.parse.quote(commit, safe='')}"
    )
    content = _read(archive_url)
    with NamedTemporaryFile(suffix=".zip") as temp:
        temp.write(content)
        temp.flush()
        from .archive_validator import extract_zip

        extracted = extract_zip(temp.name, destination)
    roots = [path for path in extracted.iterdir() if path.is_dir()]
    top_level_files = [path for path in extracted.iterdir() if path.is_file()]
    project = roots[0] if len(roots) == 1 and not top_level_files else extracted
    return RepositoryMetadata(owner, name, data.get("description") or "", branch, commit), project
