import json

import pytest

from codegraph.graph import CodeGraph
from codegraph.ingestion.github_importer import import_repository, parse_repository_url
from codegraph.intelligence import render_report, unused_candidates
from codegraph.pipeline import analyze_path


def test_github_url_validation() -> None:
    assert parse_repository_url("https://github.com/owner/project.git") == ("owner", "project")
    for url in (
        "http://github.com/owner/project",
        "https://github.com.evil.example/owner/project",
        "https://github.com/owner/project/tree/main",
        "https://user@github.com/owner/project",
    ):
        with pytest.raises(ValueError):
            parse_repository_url(url)


def test_reports_and_unused_candidates(demo_path) -> None:
    analysis = analyze_path(demo_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    assert '"repository"' in render_report(analysis, graph, "json")
    assert "CodeGraph report" in render_report(analysis, graph, "markdown")
    candidates = unused_candidates(graph)
    assert all("manual review required" in row["status"] for row in candidates)


def test_github_import_pins_archive_to_resolved_commit(monkeypatch, tmp_path) -> None:
    commit = "a" * 40
    responses = iter(
        [
            json.dumps({"default_branch": "stable", "description": "demo"}).encode(),
            json.dumps({"sha": commit}).encode(),
            b"archive",
        ]
    )
    urls = []

    def fake_read(url, **kwargs):
        urls.append(url)
        return next(responses)

    extracted = tmp_path / "extracted"
    extracted.mkdir()
    monkeypatch.setattr("codegraph.ingestion.github_importer._read", fake_read)
    monkeypatch.setattr(
        "codegraph.ingestion.archive_validator.extract_zip",
        lambda archive, destination: extracted,
    )

    metadata, project = import_repository(
        "https://github.com/example/project", tmp_path / "destination"
    )

    assert metadata.commit == commit
    assert project == extracted
    assert urls[-1].endswith(f"/zip/{commit}")


def test_github_import_rejects_missing_commit_sha(monkeypatch, tmp_path) -> None:
    responses = iter(
        [
            json.dumps({"default_branch": "stable"}).encode(),
            json.dumps({"sha": ""}).encode(),
        ]
    )
    monkeypatch.setattr(
        "codegraph.ingestion.github_importer._read", lambda *args, **kwargs: next(responses)
    )

    with pytest.raises(ValueError, match="valid commit SHA"):
        import_repository("https://github.com/example/project", tmp_path / "destination")
