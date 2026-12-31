from __future__ import annotations

import json
import platform
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .analysis import stable_id
from .models import Analysis, Edge, Symbol, Warning

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS repositories (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, owner TEXT, url TEXT, local_path TEXT NOT NULL UNIQUE,
 default_branch TEXT, latest_commit TEXT, created_at TEXT NOT NULL, last_indexed_at TEXT,
 status TEXT NOT NULL DEFAULT 'ready'
);
CREATE TABLE IF NOT EXISTS analysis_snapshots (
 id TEXT PRIMARY KEY, repository_id TEXT NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
 commit_hash TEXT, created_at TEXT NOT NULL, analyzer_version TEXT NOT NULL,
 python_version TEXT NOT NULL, status TEXT NOT NULL, statistics_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_snapshots_repository
 ON analysis_snapshots(repository_id, created_at);
CREATE TABLE IF NOT EXISTS files (
 id TEXT NOT NULL, snapshot_id TEXT NOT NULL REFERENCES analysis_snapshots(id) ON DELETE CASCADE,
 file_path TEXT NOT NULL, content_hash TEXT NOT NULL, parse_status TEXT NOT NULL,
 PRIMARY KEY(snapshot_id, file_path), UNIQUE(snapshot_id, id)
);
CREATE TABLE IF NOT EXISTS nodes (
 id TEXT NOT NULL, snapshot_id TEXT NOT NULL REFERENCES analysis_snapshots(id) ON DELETE CASCADE,
 type TEXT NOT NULL, name TEXT NOT NULL, qualified_name TEXT NOT NULL, module_name TEXT NOT NULL,
 file_path TEXT NOT NULL, start_line INTEGER NOT NULL, end_line INTEGER NOT NULL,
 parent_id TEXT, metadata_json TEXT NOT NULL, PRIMARY KEY(snapshot_id, id)
);
CREATE INDEX IF NOT EXISTS idx_nodes_name ON nodes(snapshot_id, name);
CREATE INDEX IF NOT EXISTS idx_nodes_qualified ON nodes(snapshot_id, qualified_name);
CREATE TABLE IF NOT EXISTS edges (
 id TEXT NOT NULL, snapshot_id TEXT NOT NULL REFERENCES analysis_snapshots(id) ON DELETE CASCADE,
 source_node_id TEXT NOT NULL, target_node_id TEXT NOT NULL, relationship_type TEXT NOT NULL,
 source_file TEXT NOT NULL, source_line INTEGER NOT NULL, confidence TEXT NOT NULL,
 resolution_status TEXT NOT NULL, evidence_json TEXT NOT NULL,
 PRIMARY KEY(snapshot_id, id),
 FOREIGN KEY(snapshot_id, source_node_id) REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE,
 FOREIGN KEY(snapshot_id, target_node_id) REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_edges_source
 ON edges(snapshot_id, source_node_id, relationship_type);
CREATE INDEX IF NOT EXISTS idx_edges_target
 ON edges(snapshot_id, target_node_id, relationship_type);
CREATE TABLE IF NOT EXISTS analysis_warnings (
 id TEXT NOT NULL, snapshot_id TEXT NOT NULL REFERENCES analysis_snapshots(id) ON DELETE CASCADE,
 file_path TEXT NOT NULL, line_number INTEGER, warning_type TEXT NOT NULL, message TEXT NOT NULL,
 PRIMARY KEY(snapshot_id, id)
);
CREATE TABLE IF NOT EXISTS metrics (
 id INTEGER PRIMARY KEY,
 snapshot_id TEXT NOT NULL REFERENCES analysis_snapshots(id) ON DELETE CASCADE,
 node_id TEXT, metric_name TEXT NOT NULL, metric_value REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS impact_reports (
 id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL REFERENCES analysis_snapshots(id) ON DELETE CASCADE,
 target_node_id TEXT NOT NULL, depth INTEGER NOT NULL, report_json TEXT NOT NULL,
 created_at TEXT NOT NULL,
 FOREIGN KEY(snapshot_id, target_node_id) REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS scan_statistics (
 id INTEGER PRIMARY KEY,
 snapshot_id TEXT NOT NULL REFERENCES analysis_snapshots(id) ON DELETE CASCADE,
 statistic_name TEXT NOT NULL, statistic_value REAL NOT NULL
);
"""


def connect(database: str | Path) -> sqlite3.Connection:
    path = Path(database)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    return connection


@contextmanager
def connection(database: str | Path):
    db = connect(database)
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize(database: str | Path) -> None:
    with connection(database):
        pass


def save_analysis(analysis: Analysis, database: str | Path) -> str:
    snapshot_id = str(uuid.uuid4())
    repository_id = stable_id(str(Path(analysis.root).resolve()), "REPOSITORY")
    created = datetime.now(UTC).isoformat()
    stats = {
        "files": int(analysis.metrics.get("scan", {}).get("files", 0)),
        "symbols": len(analysis.symbols),
        "edges": len(analysis.edges),
        "warnings": len(analysis.warnings),
    }
    with connection(database) as db:
        db.execute(
            """INSERT INTO repositories
               (id,name,owner,url,local_path,default_branch,latest_commit,created_at,last_indexed_at,status)
               VALUES(?,?,?,?,?,?,?,?,?,'ready')
               ON CONFLICT(local_path) DO UPDATE SET name=excluded.name,
                 owner=COALESCE(excluded.owner,repositories.owner),
                 url=COALESCE(excluded.url,repositories.url),
                 default_branch=COALESCE(excluded.default_branch,repositories.default_branch),
                 latest_commit=COALESCE(excluded.latest_commit,repositories.latest_commit),
                 last_indexed_at=excluded.last_indexed_at,status='ready'""",
            (
                repository_id,
                analysis.repository,
                analysis.owner,
                analysis.url,
                analysis.root,
                analysis.default_branch,
                analysis.commit,
                created,
                created,
            ),
        )
        repository_row = db.execute(
            "SELECT id FROM repositories WHERE local_path=?", (analysis.root,)
        ).fetchone()
        repository_id = repository_row["id"]
        db.execute(
            """INSERT INTO analysis_snapshots
               (id,repository_id,commit_hash,created_at,analyzer_version,python_version,status,statistics_json)
               VALUES(?,?,?,?,?,?,'complete',?)""",
            (
                snapshot_id,
                repository_id,
                analysis.commit,
                created,
                "0.1.0",
                platform.python_version(),
                json.dumps(stats, sort_keys=True),
            ),
        )
        for path, digest in analysis.hashes.items():
            file_id = stable_id(snapshot_id, path)
            db.execute(
                "INSERT INTO files VALUES(?,?,?,?,?)",
                (file_id, snapshot_id, path, digest, "parsed"),
            )
        for symbol in analysis.symbols.values():
            db.execute(
                """INSERT INTO nodes VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    symbol.id,
                    snapshot_id,
                    symbol.kind,
                    symbol.name,
                    symbol.qualified_name,
                    symbol.module,
                    symbol.file_path,
                    symbol.start_line,
                    symbol.end_line,
                    symbol.parent_id,
                    json.dumps(symbol.metadata, sort_keys=True),
                ),
            )
        edge_ids: set[str] = set()
        node_ids = set(analysis.symbols)
        for edge in analysis.edges:
            if edge.source not in node_ids or edge.target not in node_ids:
                raise ValueError(f"Edge endpoint missing: {edge.source} -> {edge.target}")
            edge_id = stable_id(edge.source, edge.target, edge.kind, edge.file_path, str(edge.line))
            if edge_id in edge_ids:
                continue
            edge_ids.add(edge_id)
            db.execute(
                """INSERT INTO edges VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    edge_id,
                    snapshot_id,
                    edge.source,
                    edge.target,
                    edge.kind,
                    edge.file_path,
                    edge.line,
                    edge.confidence,
                    "resolved",
                    json.dumps({"explanation": edge.explanation}, sort_keys=True),
                ),
            )
        for warning in analysis.warnings:
            warning_id = stable_id(
                warning.file_path, str(warning.line), warning.kind, warning.message
            )
            db.execute(
                "INSERT OR IGNORE INTO analysis_warnings VALUES(?,?,?,?,?,?)",
                (
                    warning_id,
                    snapshot_id,
                    warning.file_path,
                    warning.line,
                    warning.kind,
                    warning.message,
                ),
            )
        for node_id, values in analysis.metrics.items():
            for name, value in values.items():
                db.execute(
                    "INSERT INTO metrics(snapshot_id,node_id,metric_name,metric_value) "
                    "VALUES(?,?,?,?)",
                    (snapshot_id, node_id if node_id != "scan" else None, name, value),
                )
                if node_id == "scan":
                    db.execute(
                        "INSERT INTO scan_statistics"
                        "(snapshot_id,statistic_name,statistic_value) VALUES(?,?,?)",
                        (snapshot_id, name, value),
                    )
    return snapshot_id


def list_repositories(database: str | Path) -> list[dict[str, Any]]:
    with connection(database) as db:
        rows = db.execute(
            """SELECT r.*, s.id AS snapshot_id, s.created_at AS snapshot_created,
                      s.statistics_json
               FROM repositories r LEFT JOIN analysis_snapshots s
                 ON s.repository_id=r.id AND s.created_at=(
                   SELECT MAX(s2.created_at) FROM analysis_snapshots s2
                   WHERE s2.repository_id=r.id AND s2.status='complete')
               ORDER BY r.name"""
        ).fetchall()
    return [dict(row) for row in rows]


def load_analysis(snapshot_id: str, database: str | Path) -> Analysis:
    with connection(database) as db:
        snapshot = db.execute(
            """SELECT r.name,r.local_path,r.owner,r.url,r.default_branch,s.commit_hash
               FROM analysis_snapshots s
               JOIN repositories r ON r.id=s.repository_id WHERE s.id=? AND s.status='complete'""",
            (snapshot_id,),
        ).fetchone()
        if snapshot is None:
            raise KeyError(f"Unknown successful snapshot: {snapshot_id}")
        nodes = db.execute("SELECT * FROM nodes WHERE snapshot_id=?", (snapshot_id,)).fetchall()
        edge_rows = db.execute("SELECT * FROM edges WHERE snapshot_id=?", (snapshot_id,)).fetchall()
        warning_rows = db.execute(
            "SELECT * FROM analysis_warnings WHERE snapshot_id=?", (snapshot_id,)
        ).fetchall()
        file_rows = db.execute("SELECT * FROM files WHERE snapshot_id=?", (snapshot_id,)).fetchall()
        metric_rows = db.execute(
            "SELECT * FROM metrics WHERE snapshot_id=?", (snapshot_id,)
        ).fetchall()
    symbols = {
        row["id"]: Symbol(
            row["id"],
            row["name"],
            row["qualified_name"],
            row["type"],
            row["module_name"],
            row["file_path"],
            row["start_line"],
            row["end_line"],
            row["parent_id"],
            json.loads(row["metadata_json"]),
        )
        for row in nodes
    }
    edges = [
        Edge(
            row["source_node_id"],
            row["target_node_id"],
            row["relationship_type"],
            row["source_file"],
            row["source_line"],
            row["confidence"],
            json.loads(row["evidence_json"]).get("explanation", ""),
        )
        for row in edge_rows
    ]
    metrics: dict[str, dict[str, float]] = {}
    hashes = {row["file_path"]: row["content_hash"] for row in file_rows}
    for row in metric_rows:
        key = row["node_id"] or "scan"
        metrics.setdefault(key, {})[row["metric_name"]] = row["metric_value"]
    warnings = [
        Warning(row["file_path"], row["line_number"], row["warning_type"], row["message"])
        for row in warning_rows
    ]
    return Analysis(
        snapshot["name"],
        snapshot["local_path"],
        symbols,
        edges,
        warnings,
        hashes,
        metrics,
        snapshot["owner"],
        snapshot["url"],
        snapshot["default_branch"],
        snapshot["commit_hash"],
    )


def delete_repository(repository_id: str, database: str | Path) -> None:
    with connection(database) as db:
        db.execute("DELETE FROM repositories WHERE id=?", (repository_id,))


def compare_snapshots(first_id: str, second_id: str, database: str | Path) -> dict[str, Any]:
    first, second = load_analysis(first_id, database), load_analysis(second_id, database)
    with connection(database) as db:
        timestamps = {
            row["id"]: row["created_at"]
            for row in db.execute(
                "SELECT id,created_at FROM analysis_snapshots WHERE id IN (?,?)",
                (first_id, second_id),
            )
        }
    first_symbols = {s.id: s for s in first.symbols.values() if s.kind != "REPOSITORY"}
    second_symbols = {s.id: s for s in second.symbols.values() if s.kind != "REPOSITORY"}
    first_edges = {(e.source, e.target, e.kind) for e in first.edges}
    second_edges = {(e.source, e.target, e.kind) for e in second.edges}
    return {
        "repository": first.repository,
        "analyzer_version": "0.1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "snapshots": [
            {"id": first_id, "created_at": timestamps[first_id], "commit": first.commit},
            {"id": second_id, "created_at": timestamps[second_id], "commit": second.commit},
        ],
        "added_symbols": sorted(second_symbols.keys() - first_symbols.keys()),
        "removed_symbols": sorted(first_symbols.keys() - second_symbols.keys()),
        "added_dependencies": sorted(map(str, second_edges - first_edges)),
        "removed_dependencies": sorted(map(str, first_edges - second_edges)),
        "modified_symbols": sorted(
            symbol_id
            for symbol_id in first_symbols.keys() & second_symbols.keys()
            if first_symbols[symbol_id].metadata != second_symbols[symbol_id].metadata
        ),
    }


def save_impact_report(
    snapshot_id: str, target_id: str, depth: int, report: dict[str, Any], database: str | Path
) -> str:
    report_id = str(uuid.uuid4())
    with connection(database) as db:
        db.execute(
            "INSERT INTO impact_reports VALUES(?,?,?,?,?,?)",
            (
                report_id,
                snapshot_id,
                target_id,
                depth,
                json.dumps(report, sort_keys=True),
                datetime.now(UTC).isoformat(),
            ),
        )
    return report_id
