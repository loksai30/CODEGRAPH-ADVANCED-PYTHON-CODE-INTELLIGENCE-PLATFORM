from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Symbol:
    id: str
    name: str
    qualified_name: str
    kind: str
    module: str
    file_path: str
    start_line: int
    end_line: int
    parent_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    kind: str
    file_path: str
    line: int
    confidence: str = "HIGH"
    explanation: str = ""


@dataclass(frozen=True)
class Warning:
    file_path: str
    line: int | None
    kind: str
    message: str


@dataclass
class Analysis:
    repository: str
    root: str
    symbols: dict[str, Symbol] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)
    warnings: list[Warning] = field(default_factory=list)
    hashes: dict[str, str] = field(default_factory=dict)
    metrics: dict[str, dict[str, float]] = field(default_factory=dict)
    owner: str | None = None
    url: str | None = None
    default_branch: str | None = None
    commit: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "repository": self.repository,
            "symbols": [asdict(item) for item in self.symbols.values()],
            "edges": [asdict(item) for item in self.edges],
            "warnings": [asdict(item) for item in self.warnings],
            "metrics": self.metrics,
        }
