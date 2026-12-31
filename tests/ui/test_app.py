from pathlib import Path

from streamlit.testing.v1 import AppTest

from codegraph.pipeline import analyze_path
from codegraph.storage import list_repositories, load_analysis, save_analysis


def test_app_empty_state_renders(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("CODEGRAPH_DB", str(tmp_path / "ui.sqlite3"))
    app = AppTest.from_file(str(Path(__file__).parents[2] / "app.py")).run(timeout=30)
    assert not app.exception
    assert any("Analyze a local project" in item.value for item in app.info)


def test_demo_button_indexes_and_renders_snapshot(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("CODEGRAPH_DB", str(tmp_path / "ui.sqlite3"))
    app = AppTest.from_file(str(Path(__file__).parents[2] / "app.py")).run(timeout=30)
    next(button for button in app.button if button.label == "Load bundled demo").click()
    app.run(timeout=30)
    assert not app.exception
    assert any("Indexed demo_repository" in item.value for item in app.success)
    assert any("Explorer" in tab.label for tab in app.tabs)


def test_snapshot_source_preview_suppressed_after_file_changes(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("CODEGRAPH_DB", str(tmp_path / "ui.sqlite3"))
    project = tmp_path / "project"
    project.mkdir()
    source = project / "sample.py"
    source.write_text("def original():\n    return True\n", encoding="utf-8")

    app = AppTest.from_file(str(Path(__file__).parents[2] / "app.py")).run(timeout=30)
    next(item for item in app.text_input if item.label == "Local directory").set_value(str(project))
    app.run(timeout=30)
    next(item for item in app.button if item.label == "Analyze directory").click()
    app.run(timeout=30)
    assert not app.exception

    source.write_text("def original():\n    return False\n", encoding="utf-8")
    app.run(timeout=30)
    assert any("Source has changed since this snapshot" in item.value for item in app.warning)


def test_reanalysis_preserves_saved_github_commit(monkeypatch, tmp_path, demo_path) -> None:
    database = tmp_path / "ui.sqlite3"
    monkeypatch.setenv("CODEGRAPH_DB", str(database))
    analysis = analyze_path(demo_path)
    analysis.owner = "example"
    analysis.url = "https://github.com/example/demo"
    analysis.default_branch = "stable"
    analysis.commit = "a" * 40
    save_analysis(analysis, database)

    app = AppTest.from_file(str(Path(__file__).parents[2] / "app.py")).run(timeout=30)
    next(button for button in app.button if button.label == "Re-analyze selected directory").click()
    app.run(timeout=30)

    assert not app.exception
    repository = list_repositories(database)[0]
    latest = load_analysis(repository["snapshot_id"], database)
    assert latest.commit == "a" * 40
