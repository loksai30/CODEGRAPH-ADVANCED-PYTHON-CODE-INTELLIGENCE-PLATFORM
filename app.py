from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
import tempfile
import uuid
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from codegraph.graph import CodeGraph
from codegraph.ingestion.archive_validator import extract_zip
from codegraph.ingestion.github_importer import import_repository
from codegraph.intelligence import impact_report, test_recommendations
from codegraph.pipeline import analyze_path
from codegraph.storage import (
    delete_repository,
    list_repositories,
    load_analysis,
    save_analysis,
    save_impact_report,
)

DATABASE = Path(
    os.environ.get("CODEGRAPH_DB", Path.home() / ".local/share/codegraph/codegraph.sqlite3")
)


def _graph_figure(graph: CodeGraph, focus: str | None = None) -> go.Figure:
    selected = graph.traverse(focus, depth=2, edge_types=("CALLS",)) if focus else []
    node_ids = {focus} if focus else set(graph.nodes)
    for row in selected:
        node_ids.add(row["symbol"].id)
        node_ids.update(row["path"])
    node_ids = set(sorted(node_ids)[:100])
    ids = sorted(node_ids)
    if not ids:
        return go.Figure()
    positions = {
        node_id: (
            math.cos(2 * math.pi * index / len(ids)),
            math.sin(2 * math.pi * index / len(ids)),
        )
        for index, node_id in enumerate(ids)
    }
    x_edges: list[float | None] = []
    y_edges: list[float | None] = []
    for edge in graph.edges:
        if edge.kind == "CALLS" and edge.source in positions and edge.target in positions:
            x_edges += [positions[edge.source][0], positions[edge.target][0], None]
            y_edges += [positions[edge.source][1], positions[edge.target][1], None]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x_edges,
            y=y_edges,
            mode="lines",
            line={"color": "#56657a", "width": 1},
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[positions[node_id][0] for node_id in ids],
            y=[positions[node_id][1] for node_id in ids],
            mode="markers+text",
            text=[graph.nodes[node_id].name for node_id in ids],
            textposition="top center",
            customdata=[graph.nodes[node_id].qualified_name for node_id in ids],
            hovertemplate="%{customdata}<extra></extra>",
            marker={
                "size": 14,
                "color": ["#5bc0be" if node_id == focus else "#718096" for node_id in ids],
            },
        )
    )
    fig.update_layout(
        height=520,
        template="plotly_dark",
        showlegend=False,
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
        xaxis={"visible": False},
        yaxis={"visible": False},
    )
    return fig


def _analyze(path: Path, metadata=None, *, repository_record=None) -> None:
    analysis = analyze_path(path)
    if metadata:
        analysis.owner = metadata.owner
        analysis.url = f"https://github.com/{metadata.owner}/{metadata.name}"
        analysis.default_branch = metadata.default_branch
        analysis.commit = metadata.commit
    elif repository_record:
        analysis.owner = repository_record["owner"]
        analysis.url = repository_record["url"]
        analysis.default_branch = repository_record["default_branch"]
        analysis.commit = repository_record["latest_commit"]
    snapshot_id = save_analysis(analysis, DATABASE)
    st.session_state["snapshot_id"] = snapshot_id
    st.session_state["repo_root"] = analysis.root
    st.success(
        f"Indexed {analysis.repository}: {len(analysis.symbols)} symbols, "
        f"{len(analysis.edges)} relationships"
    )


def main() -> None:
    st.set_page_config(page_title="CodeGraph", page_icon="◈", layout="wide")
    st.title("◈ CodeGraph")
    st.caption("Understand your code before changing it.")
    with st.sidebar:
        st.header("Analyze a repository")
        if st.button("Load bundled demo"):
            try:
                _analyze(Path(__file__).parent / "examples" / "demo_repository")
            except (OSError, ValueError, sqlite3.Error) as exc:
                st.error(str(exc))
        local_path = st.text_input("Local directory", placeholder="/path/to/project")
        if st.button("Analyze directory", disabled=not local_path):
            try:
                _analyze(Path(local_path))
            except (OSError, ValueError, sqlite3.Error) as exc:
                st.error(str(exc))
        uploaded = st.file_uploader("Or upload a ZIP archive", type=["zip"])
        if uploaded and st.button("Analyze ZIP"):
            try:
                imports_root = DATABASE.parent / "imports"
                imports_root.mkdir(parents=True, exist_ok=True)
                persistent = imports_root / f"zip-{uuid.uuid4().hex}"
                with tempfile.TemporaryDirectory(prefix="codegraph-") as temp_dir:
                    archive = Path(temp_dir) / "upload.zip"
                    archive.write_bytes(uploaded.getvalue())
                    extract_zip(archive, persistent)
                project_dirs = [entry for entry in persistent.iterdir() if entry.is_dir()]
                top_level_files = [entry for entry in persistent.iterdir() if entry.is_file()]
                project = (
                    project_dirs[0]
                    if len(project_dirs) == 1 and not top_level_files
                    else persistent
                )
                _analyze(project)
            except (OSError, ValueError, sqlite3.Error) as exc:
                st.error(str(exc))
        github_url = st.text_input("Public GitHub repository URL")
        if github_url and st.button("Import and analyze"):
            try:
                destination = DATABASE.parent / "imports" / f"github-{uuid.uuid4().hex}"
                destination.parent.mkdir(parents=True, exist_ok=True)
                metadata, project = import_repository(github_url, destination)
                st.caption(
                    f"{metadata.owner}/{metadata.name} · {metadata.default_branch} · "
                    f"{metadata.commit[:10]}"
                )
                _analyze(project, metadata)
            except (OSError, ValueError, sqlite3.Error) as exc:
                st.error(str(exc))
        st.divider()
        st.subheader("Saved repositories")
        try:
            repositories = list_repositories(DATABASE)
        except (OSError, sqlite3.Error) as exc:
            st.error(f"Could not open database: {exc}")
            repositories = []
        if repositories:
            labels = {f"{row['name']} · {row['id'][:8]}": row for row in repositories}
            selected_repo = st.selectbox("Repository", list(labels))
            row = labels[selected_repo]
            if row["snapshot_id"] and st.button("Open latest snapshot"):
                st.session_state["snapshot_id"] = row["snapshot_id"]
            if st.button("Re-analyze selected directory"):
                try:
                    _analyze(Path(row["local_path"]), repository_record=row)
                except (OSError, ValueError, sqlite3.Error) as exc:
                    st.error(str(exc))
            if st.button("Delete repository history"):
                try:
                    delete_repository(row["id"], DATABASE)
                    st.session_state.pop("snapshot_id", None)
                    st.rerun()
                except sqlite3.Error as exc:
                    st.error(f"Could not delete repository history: {exc}")

    snapshot_id = st.session_state.get("snapshot_id")
    if not snapshot_id:
        st.info(
            "Analyze a local project, upload a ZIP, or load a public GitHub repository "
            "to get started."
        )
        return
    try:
        analysis = load_analysis(snapshot_id, DATABASE)
    except (KeyError, OSError, sqlite3.Error) as exc:
        st.error(f"Snapshot is unavailable: {exc}")
        return
    graph = CodeGraph(analysis.symbols, analysis.edges)
    stats = graph.statistics()
    columns = st.columns(5)
    for column, key in zip(columns, ("modules", "functions", "classes", "calls", "cycles")):
        column.metric(key.title(), stats[key])
    if analysis.warnings:
        with st.expander(f"Analysis warnings ({len(analysis.warnings)})"):
            if len(analysis.warnings) > 200:
                st.caption("Showing the first 200 warnings.")
            st.dataframe(
                [warning.__dict__ for warning in analysis.warnings[:200]],
                use_container_width=True,
            )
    tabs = st.tabs(["Explorer", "Impact", "Architecture", "Complexity"])
    symbols = [
        symbol
        for symbol in analysis.symbols.values()
        if symbol.kind not in {"REPOSITORY", "MODULE"}
    ]
    with tabs[0]:
        query = st.text_input("Search symbols", key="symbol_search").casefold()
        matches = [symbol for symbol in symbols if query in symbol.qualified_name.casefold()]
        if matches:
            selected = st.selectbox("Symbol", matches, format_func=lambda item: item.qualified_name)
            st.code(f"{selected.file_path}:{selected.start_line} · {selected.kind}")
            try:
                source_path = Path(analysis.root) / selected.file_path
                repository_root = Path(analysis.root).resolve()
                resolved_source = source_path.resolve(strict=True)
                if source_path.is_symlink() or repository_root not in resolved_source.parents:
                    raise ValueError("Source path is outside the indexed repository")
                source_bytes = resolved_source.read_bytes()
                expected_hash = analysis.hashes.get(selected.file_path)
                source_matches = (
                    expected_hash is not None
                    and hashlib.sha256(source_bytes).hexdigest() == expected_hash
                )
                if not source_matches:
                    st.warning("Source has changed since this snapshot; preview is suppressed.")
                else:
                    source_lines = source_bytes.decode("utf-8").splitlines()
                    st.code(
                        "\n".join(source_lines[selected.start_line - 1 : selected.end_line]),
                        language="python",
                    )
            except (OSError, ValueError):
                st.warning("Source file is not available at its indexed path.")
            st.plotly_chart(_graph_figure(graph, selected.id), use_container_width=True)
        else:
            st.info("No matching symbols.")
    with tabs[1]:
        callable_symbols = [
            symbol
            for symbol in symbols
            if symbol.kind in {"FUNCTION", "ASYNC_FUNCTION", "NESTED_FUNCTION", "METHOD"}
        ]
        if callable_symbols:
            target = st.selectbox(
                "Changed symbol",
                callable_symbols,
                format_func=lambda item: item.qualified_name,
                key="impact_target",
            )
            depth = st.slider("Caller depth", 1, 8, 2)
            report = impact_report(
                graph, target.id, depth, analysis=analysis, snapshot_id=snapshot_id
            )
            report_key = (snapshot_id, target.id, depth)
            if st.session_state.get("saved_impact_key") != report_key:
                try:
                    save_impact_report(snapshot_id, target.id, depth, report, DATABASE)
                    st.session_state["saved_impact_key"] = report_key
                except sqlite3.Error as exc:
                    st.error(f"Could not save impact report: {exc}")
            st.write(
                f"{len(report['affected'])} affected callers across "
                f"{len(report['affected_files'])} files"
            )
            st.dataframe(report["affected"], use_container_width=True)
            st.subheader("Test recommendations")
            st.dataframe(test_recommendations(graph, target.id, depth), use_container_width=True)
            st.download_button(
                "Download impact JSON",
                json.dumps(report, indent=2),
                file_name="codegraph-impact.json",
                mime="application/json",
            )
    with tabs[2]:
        cycles = graph.strongly_connected_components(("IMPORTS",))
        st.write(f"Detected {len(cycles)} import cycle group(s).")
        st.dataframe(
            [[analysis.symbols[node].qualified_name for node in group] for group in cycles],
            use_container_width=True,
        )
        modules = [symbol for symbol in analysis.symbols.values() if symbol.kind == "MODULE"]
        rows = []
        for module in modules:
            outgoing = sum(edge.kind == "IMPORTS" for edge in graph.outgoing.get(module.id, []))
            incoming = sum(edge.kind == "IMPORTS" for edge in graph.incoming.get(module.id, []))
            rows.append({"module": module.qualified_name, "fan_out": outgoing, "fan_in": incoming})
        st.dataframe(
            sorted(rows, key=lambda row: (-row["fan_out"], row["module"])), use_container_width=True
        )
    with tabs[3]:
        metric_rows = [
            {
                "symbol": symbol.qualified_name,
                "file": symbol.file_path,
                **analysis.metrics[symbol.id],
            }
            for symbol in symbols
            if symbol.id in analysis.metrics
            and symbol.kind in {"FUNCTION", "ASYNC_FUNCTION", "NESTED_FUNCTION", "METHOD"}
        ]
        if metric_rows:
            st.dataframe(metric_rows, use_container_width=True)
        else:
            st.info("No function metrics are available.")


if __name__ == "__main__":
    main()
