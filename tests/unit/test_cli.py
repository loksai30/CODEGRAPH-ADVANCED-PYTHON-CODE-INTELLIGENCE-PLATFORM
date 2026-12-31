import json
import os
import sqlite3
import subprocess
import sys


def test_impact_cli_uses_analysis_pipeline(demo_path, tmp_path) -> None:
    environment = os.environ.copy()
    environment["CODEGRAPH_DB"] = str(tmp_path / "cli.sqlite3")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "codegraph",
            "impact",
            str(demo_path),
            "auth.token.verify_token",
            "--depth",
            "2",
        ],
        capture_output=True,
        text=True,
        check=True,
        env=environment,
    )
    report = json.loads(result.stdout)
    names = {row["qualified_name"] for row in report["affected"]}
    assert "auth.session.login_user" in names
    assert "auth.session.refresh_session" in names
    assert "app.controller.handle_login" in names
    assert "app.controller.unrelated_operation" not in names
    with sqlite3.connect(environment["CODEGRAPH_DB"]) as database:
        assert database.execute("SELECT COUNT(*) FROM impact_reports").fetchone()[0] == 1


def test_cli_exports_dependency_report(demo_path, tmp_path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "codegraph",
            "export",
            str(demo_path),
            "--kind",
            "dependencies",
            "--format",
            "json",
            "--database",
            str(tmp_path / "cli.sqlite3"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(result.stdout)
    assert report["edges"]


def test_cli_reports_database_errors(demo_path, tmp_path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "codegraph",
            "analyze",
            str(demo_path),
            "--database",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "codegraph:" in result.stderr
