from __future__ import annotations

import csv
import io
import json
import platform
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from .graph import CodeGraph
from .models import Analysis


def impact_report(
    graph: CodeGraph,
    target_id: str,
    depth: int = 2,
    *,
    analysis: Analysis | None = None,
    snapshot_id: str | None = None,
) -> dict[str, Any]:
    target = graph.nodes[target_id]
    impacts = graph.traverse(target_id, direction="incoming", depth=depth, edge_types=("CALLS",))
    rows = []
    for item in impacts:
        symbol = item["symbol"]
        rows.append(
            {
                "symbol_id": symbol.id,
                "qualified_name": symbol.qualified_name,
                "file_path": symbol.file_path,
                "depth": item["depth"],
                "path": [graph.nodes[node].qualified_name for node in reversed(item["path"])],
                "evidence_file": item["evidence"].file_path,
                "evidence_line": item["evidence"].line,
                "confidence": item["evidence"].confidence,
            }
        )
    report: dict[str, Any] = {
        "target": target.qualified_name,
        "depth": depth,
        "affected": rows,
        "affected_files": sorted({row["file_path"] for row in rows}),
        "generated_at": datetime.now(UTC).isoformat(),
        "analyzer_version": "0.1.0",
    }
    if analysis:
        report.update(
            {
                "repository": analysis.repository,
                "repository_url": analysis.url,
                "commit": analysis.commit,
            }
        )
    if snapshot_id:
        report["snapshot_id"] = snapshot_id
    return report


def test_recommendations(graph: CodeGraph, target_id: str, depth: int = 2) -> list[dict[str, str]]:
    affected = {
        target_id,
        *(
            item["symbol"].id
            for item in graph.traverse(
                target_id, direction="incoming", depth=depth, edge_types=("CALLS",)
            )
        ),
    }
    affected_modules = {graph.nodes[node].module for node in affected}
    recommendations: dict[str, dict[str, str]] = {}
    for symbol in graph.nodes.values():
        if not (
            symbol.file_path.startswith("tests/")
            or "/tests/" in symbol.file_path
            or symbol.name.startswith("test_")
        ):
            continue
        if symbol.kind not in {"FUNCTION", "ASYNC_FUNCTION", "METHOD"}:
            continue
        for edge in graph.outgoing.get(symbol.id, []):
            if edge.kind == "TESTS" and edge.target in affected:
                target = graph.nodes[edge.target]
                recommendations[symbol.id] = {
                    "test": symbol.qualified_name,
                    "path": symbol.file_path,
                    "related_symbol": target.qualified_name,
                    "reason": "Direct test call reaches an affected symbol",
                    "evidence": f"{edge.file_path}:{edge.line}",
                }
        module_node = next(
            (
                node
                for node in graph.nodes.values()
                if node.kind == "MODULE" and node.module == symbol.module
            ),
            None,
        )
        if module_node:
            for edge in graph.outgoing.get(module_node.id, []):
                if edge.kind == "IMPORTS" and graph.nodes[edge.target].module in affected_modules:
                    recommendations.setdefault(
                        symbol.id,
                        {
                            "test": symbol.qualified_name,
                            "path": symbol.file_path,
                            "related_symbol": graph.nodes[edge.target].module,
                            "reason": "Test module imports an affected module",
                            "evidence": f"{edge.file_path}:{edge.line}",
                        },
                    )
    return sorted(recommendations.values(), key=lambda row: (row["path"], row["test"]))


def unused_candidates(graph: CodeGraph) -> list[dict[str, str]]:
    output = []
    for symbol in graph.nodes.values():
        if symbol.kind not in {"FUNCTION", "ASYNC_FUNCTION", "METHOD", "PROPERTY"}:
            continue
        if any(
            edge.kind in {"CALLS", "REFERENCES", "TESTS"}
            for edge in graph.incoming.get(symbol.id, [])
        ):
            continue
        if symbol.name in {"main", "__main__"} or symbol.metadata.get("decorators"):
            continue
        output.append(
            {
                "symbol": symbol.qualified_name,
                "path": symbol.file_path,
                "reason": "No known internal incoming relationship; "
                "dynamic references are not visible",
                "status": "Potentially unused - manual review required",
            }
        )
    return sorted(output, key=lambda row: (row["path"], row["symbol"]))


def report_payload(
    analysis: Analysis,
    graph: CodeGraph,
    kind: str = "architecture",
    snapshot_id: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "repository": analysis.repository,
        "root": analysis.root,
        "owner": analysis.owner,
        "url": analysis.url,
        "default_branch": analysis.default_branch,
        "commit": analysis.commit,
        "created_at": datetime.now(UTC).isoformat(),
        "analyzer_version": "0.1.0",
        "python_version": platform.python_version(),
        "statistics": graph.statistics(),
    }
    if snapshot_id:
        payload["snapshot_id"] = snapshot_id
    if kind == "architecture":
        payload.update(
            {
                "modules": [
                    asdict(node) for node in analysis.symbols.values() if node.kind == "MODULE"
                ],
                "cycles": [
                    [analysis.symbols[node].qualified_name for node in component]
                    for component in graph.strongly_connected_components(("IMPORTS",))
                ],
                "warnings": [asdict(warning) for warning in analysis.warnings],
            }
        )
    elif kind == "dependencies":
        payload["edges"] = [asdict(edge) for edge in analysis.edges]
    else:
        raise ValueError(f"Unknown report kind: {kind}")
    return payload


def render_report(
    analysis: Analysis,
    graph: CodeGraph,
    format_name: str,
    kind: str = "architecture",
    snapshot_id: str | None = None,
) -> str:
    payload = report_payload(analysis, graph, kind, snapshot_id)
    if format_name == "json":
        return json.dumps(payload, indent=2, sort_keys=True)
    if format_name == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=(
                "repository",
                "snapshot_id",
                "generated_at",
                "analyzer_version",
                "source",
                "target",
                "kind",
                "file_path",
                "line",
                "confidence",
                "explanation",
            ),
        )
        writer.writeheader()
        metadata = {
            "repository": analysis.repository,
            "snapshot_id": snapshot_id or "",
            "generated_at": payload["created_at"],
            "analyzer_version": payload["analyzer_version"],
        }
        if not analysis.edges:
            writer.writerow(metadata)
        for edge in analysis.edges:
            writer.writerow({**metadata, **asdict(edge)})
        return output.getvalue()
    if format_name == "markdown":
        stats = payload["statistics"]
        lines = [
            f"# CodeGraph report: {analysis.repository}",
            "",
            f"- Generated: {payload['created_at']}",
            f"- Analyzer: {payload['analyzer_version']}",
            f"- Nodes: {stats['nodes']}; edges: {stats['edges']}",
            f"- Modules: {stats['modules']}; calls: {stats['calls']}; imports: {stats['imports']}",
            "",
        ]
        if analysis.url:
            lines.insert(2, f"- Repository: {analysis.url}")
        if analysis.commit:
            lines.insert(3, f"- Commit: `{analysis.commit}`")
        if snapshot_id:
            lines.insert(4, f"- Snapshot: `{snapshot_id}`")
        if "cycles" in payload:
            lines.extend(["## Import cycles", ""])
            lines.extend(f"- {' -> '.join(cycle)}" for cycle in payload["cycles"])
            if not payload["cycles"]:
                lines.append("- None detected")
        lines.extend(["", "## Warnings", ""])
        lines.extend(
            f"- `{w.file_path}:{w.line or 0}` {w.kind}: {w.message}"
            for w in analysis.warnings[:200]
        )
        if "edges" in payload:
            lines.extend(["", "## Dependency evidence", ""])
            lines.extend(
                f"- `{edge.file_path}:{edge.line}` {edge.source} -> {edge.target} "
                f"({edge.kind}, {edge.confidence})"
                for edge in analysis.edges[:500]
            )
        return "\n".join(lines)
    raise ValueError(f"Unsupported report format: {format_name}")
