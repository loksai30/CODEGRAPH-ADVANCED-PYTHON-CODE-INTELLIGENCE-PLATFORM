from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

from .graph import CodeGraph
from .intelligence import impact_report, render_report
from .models import Analysis
from .pipeline import analyze_path
from .storage import compare_snapshots, initialize, save_analysis, save_impact_report


def default_database() -> Path:
    return Path(
        os.environ.get("CODEGRAPH_DB", Path.home() / ".local/share/codegraph/codegraph.sqlite3")
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codegraph", description="Explore Python dependencies without executing source"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser(
        "analyze", help="Analyze a local Python repository and save a snapshot"
    )
    analyze.add_argument("path", type=Path)
    analyze.add_argument("--database", type=Path, default=default_database())
    impact = commands.add_parser("impact", help="List callers affected by a symbol change")
    impact.add_argument("path", type=Path)
    impact.add_argument("symbol")
    impact.add_argument("--depth", type=int, default=2)
    impact.add_argument("--database", type=Path, default=default_database())
    graph = commands.add_parser("graph", help="Export the analyzed dependency graph")
    graph.add_argument("path", type=Path)
    graph.add_argument("--database", type=Path, default=default_database())
    cycles = commands.add_parser("cycles", help="List module import cycles")
    cycles.add_argument("path", type=Path)
    cycles.add_argument("--database", type=Path, default=default_database())
    compare = commands.add_parser("compare", help="Compare two stored snapshots")
    compare.add_argument("first_snapshot")
    compare.add_argument("second_snapshot")
    compare.add_argument("--database", type=Path, default=default_database())
    export = commands.add_parser("export", help="Analyze and export a report")
    export.add_argument("path", type=Path)
    export.add_argument("--format", choices=("json", "csv", "markdown"), default="json")
    export.add_argument("--kind", choices=("architecture", "dependencies"), default="architecture")
    export.add_argument("--database", type=Path, default=default_database())
    return parser


def _resolve_symbol(analysis: Analysis, query: str) -> str:
    matches = [
        symbol.id
        for symbol in analysis.symbols.values()
        if symbol.qualified_name == query or symbol.name == query
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one symbol matching {query!r}; found {len(matches)}")
    return matches[0]


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "compare":
            initialize(args.database)
            print(
                json.dumps(
                    compare_snapshots(args.first_snapshot, args.second_snapshot, args.database),
                    indent=2,
                )
            )
            return 0
        analysis = analyze_path(args.path)
        graph = CodeGraph(analysis.symbols, analysis.edges)
        snapshot_id = save_analysis(analysis, args.database)
        if args.command == "analyze":
            print(
                json.dumps(
                    {
                        "snapshot_id": snapshot_id,
                        "statistics": graph.statistics(),
                        "warnings": len(analysis.warnings),
                    },
                    indent=2,
                )
            )
        elif args.command == "impact":
            target_id = _resolve_symbol(analysis, args.symbol)
            report = impact_report(
                graph,
                target_id,
                args.depth,
                analysis=analysis,
                snapshot_id=snapshot_id,
            )
            save_impact_report(snapshot_id, target_id, args.depth, report, args.database)
            print(json.dumps(report, indent=2))
        elif args.command == "graph":
            print(
                json.dumps(
                    {"nodes": list(analysis.symbols.values()), "edges": analysis.edges},
                    default=lambda obj: obj.__dict__,
                    indent=2,
                )
            )
        elif args.command == "cycles":
            cycles = [
                [analysis.symbols[node].qualified_name for node in group]
                for group in graph.strongly_connected_components(("IMPORTS",))
            ]
            print(json.dumps(cycles, indent=2))
        elif args.command == "export":
            print(
                render_report(
                    analysis, graph, args.format, kind=args.kind, snapshot_id=snapshot_id
                ),
                end="\n",
            )
        return 0
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        print(f"codegraph: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
