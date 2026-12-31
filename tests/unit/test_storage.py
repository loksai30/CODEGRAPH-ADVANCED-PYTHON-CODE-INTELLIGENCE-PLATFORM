import sqlite3

import pytest

from codegraph.graph import CodeGraph
from codegraph.models import Edge
from codegraph.pipeline import analyze_path
from codegraph.storage import (
    compare_snapshots,
    delete_repository,
    list_repositories,
    load_analysis,
    save_analysis,
    save_impact_report,
)


def test_snapshot_round_trip_and_compare(tmp_path) -> None:
    database = tmp_path / "codegraph.sqlite3"
    repository = tmp_path / "repo"
    repository.mkdir()
    (repository / "helper.py").write_text("def removed(): return True\n", encoding="utf-8")
    (repository / "main.py").write_text(
        "from helper import removed\ndef caller(): return removed()\n",
        encoding="utf-8",
    )
    first = analyze_path(repository)
    first.owner = "example"
    first.url = "https://github.com/example/repo"
    first.default_branch = "stable"
    first.commit = "commit-sha"
    first_id = save_analysis(first, database)
    loaded = load_analysis(first_id, database)
    assert len(loaded.symbols) == len(first.symbols)
    assert loaded.owner == "example"
    assert loaded.commit == "commit-sha"
    assert loaded.hashes == first.hashes
    assert loaded.metrics
    graph = CodeGraph(loaded.symbols, loaded.edges)
    assert graph.statistics()["calls"] > 0
    assert any(edge.file_path == "main.py" and edge.line == 2 for edge in loaded.edges)

    (repository / "helper.py").unlink()
    (repository / "main.py").write_text(
        "def added(): return True\n",
        encoding="utf-8",
    )
    second_id = save_analysis(analyze_path(repository), database)
    delta = compare_snapshots(first_id, second_id, database)
    assert delta["added_symbols"]
    assert delta["removed_symbols"]
    latest = load_analysis(second_id, database)
    new_graph = CodeGraph(latest.symbols, latest.edges)
    assert not any(symbol.name == "removed" for symbol in new_graph.nodes.values())


def test_delete_repository_cascades(demo_path, tmp_path) -> None:
    database = tmp_path / "codegraph.sqlite3"
    save_analysis(analyze_path(demo_path), database)
    repo = list_repositories(database)[0]
    delete_repository(repo["id"], database)
    assert list_repositories(database) == []


def test_invalid_edge_rolls_back_new_snapshot(demo_path, tmp_path) -> None:
    database = tmp_path / "codegraph.sqlite3"
    first_id = save_analysis(analyze_path(demo_path), database)
    invalid = analyze_path(demo_path)
    invalid.edges.append(Edge("missing", "also-missing", "CALLS", "bad.py", 1))
    with pytest.raises(ValueError, match="endpoint"):
        save_analysis(invalid, database)
    assert load_analysis(first_id, database).symbols


def test_impact_report_requires_snapshot_owned_target(demo_path, tmp_path) -> None:
    database = tmp_path / "codegraph.sqlite3"
    snapshot_id = save_analysis(analyze_path(demo_path), database)
    with pytest.raises(sqlite3.IntegrityError):
        save_impact_report(snapshot_id, "missing-node", 2, {}, database)
