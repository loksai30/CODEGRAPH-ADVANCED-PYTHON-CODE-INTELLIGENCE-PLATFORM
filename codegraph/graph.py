from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any

from .models import Edge, Symbol


@dataclass
class CodeGraph:
    nodes: dict[str, Symbol]
    edges: list[Edge]

    def __post_init__(self) -> None:
        self.outgoing: dict[str, list[Edge]] = defaultdict(list)
        self.incoming: dict[str, list[Edge]] = defaultdict(list)
        seen: set[tuple[str, str, str, str, int]] = set()
        unique: list[Edge] = []
        for edge in self.edges:
            if edge.source not in self.nodes or edge.target not in self.nodes:
                raise ValueError(f"Edge endpoint missing: {edge.source} -> {edge.target}")
            key = (edge.source, edge.target, edge.kind, edge.file_path, edge.line)
            if key in seen:
                continue
            seen.add(key)
            unique.append(edge)
            self.outgoing[edge.source].append(edge)
            self.incoming[edge.target].append(edge)
        self.edges = unique

    def traverse(
        self,
        start: str,
        *,
        direction: str = "outgoing",
        depth: int = 2,
        edge_types: Iterable[str] = ("CALLS",),
    ) -> list[dict[str, Any]]:
        if start not in self.nodes:
            raise KeyError(f"Unknown symbol: {start}")
        if depth < 0:
            raise ValueError("depth must be non-negative")
        if direction not in {"outgoing", "incoming"}:
            raise ValueError("direction must be outgoing or incoming")
        allowed = set(edge_types)
        adjacency = self.outgoing if direction == "outgoing" else self.incoming
        queue = deque([(start, 0, [start])])
        visited = {start}
        result: list[dict[str, Any]] = []
        while queue:
            node_id, distance, path = queue.popleft()
            if distance == depth:
                continue
            for edge in adjacency.get(node_id, []):
                if edge.kind not in allowed:
                    continue
                next_id = edge.target if direction == "outgoing" else edge.source
                if next_id in visited:
                    continue
                visited.add(next_id)
                next_path = path + [next_id]
                result.append(
                    {
                        "symbol": self.nodes[next_id],
                        "depth": distance + 1,
                        "path": next_path,
                        "evidence": edge,
                    }
                )
                queue.append((next_id, distance + 1, next_path))
        return result

    def shortest_path(
        self,
        source: str,
        target: str,
        edge_types: Iterable[str] = ("CALLS",),
    ) -> list[str] | None:
        if source not in self.nodes or target not in self.nodes:
            raise KeyError("Unknown source or target symbol")
        if source == target:
            return [source]
        allowed = set(edge_types)
        queue = deque([source])
        previous: dict[str, str | None] = {source: None}
        while queue:
            current = queue.popleft()
            for edge in self.outgoing.get(current, []):
                if edge.kind not in allowed or edge.target in previous:
                    continue
                previous[edge.target] = current
                if edge.target == target:
                    path = [target]
                    while previous[path[-1]] is not None:
                        path.append(previous[path[-1]])  # type: ignore[arg-type]
                    return list(reversed(path))
                queue.append(edge.target)
        return None

    def strongly_connected_components(
        self,
        edge_types: Iterable[str] = ("IMPORTS",),
    ) -> list[list[str]]:
        allowed = set(edge_types)
        index = 0
        indices: dict[str, int] = {}
        low: dict[str, int] = {}
        stack: list[str] = []
        on_stack: set[str] = set()
        components: list[list[str]] = []

        for node in sorted(self.nodes):
            if node in indices:
                continue
            indices[node] = low[node] = index
            index += 1
            stack.append(node)
            on_stack.add(node)
            frames: list[tuple[str, Iterator[str], str | None]] = [
                (
                    node,
                    iter(
                        edge.target for edge in self.outgoing.get(node, []) if edge.kind in allowed
                    ),
                    None,
                )
            ]
            while frames:
                current, targets, parent = frames[-1]
                try:
                    target = next(targets)
                except StopIteration:
                    frames.pop()
                    if parent is not None:
                        low[parent] = min(low[parent], low[current])
                    if low[current] == indices[current]:
                        component: list[str] = []
                        while True:
                            member = stack.pop()
                            on_stack.remove(member)
                            component.append(member)
                            if member == current:
                                break
                        if len(component) > 1 or any(
                            edge.kind in allowed and edge.target == current
                            for edge in self.outgoing.get(current, [])
                        ):
                            components.append(sorted(component))
                    continue
                if target not in indices:
                    indices[target] = low[target] = index
                    index += 1
                    stack.append(target)
                    on_stack.add(target)
                    frames.append(
                        (
                            target,
                            iter(
                                edge.target
                                for edge in self.outgoing.get(target, [])
                                if edge.kind in allowed
                            ),
                            current,
                        )
                    )
                elif target in on_stack:
                    low[current] = min(low[current], indices[target])
        return components

    def statistics(self) -> dict[str, int | float]:
        kinds: dict[str, int] = defaultdict(int)
        for node in self.nodes.values():
            kinds[node.kind] += 1
        edge_kinds: dict[str, int] = defaultdict(int)
        for edge in self.edges:
            edge_kinds[edge.kind] += 1
        modules = [node for node in self.nodes.values() if node.kind == "MODULE"]
        counts = [len([e for e in self.outgoing[n.id] if e.kind == "IMPORTS"]) for n in modules]
        return {
            "nodes": len(self.nodes),
            "edges": len(self.edges),
            "modules": len(modules),
            "functions": sum(kinds[k] for k in ("FUNCTION", "ASYNC_FUNCTION", "NESTED_FUNCTION")),
            "classes": kinds["CLASS"],
            "imports": edge_kinds["IMPORTS"],
            "calls": edge_kinds["CALLS"],
            "cycles": len(self.strongly_connected_components()),
            "average_module_dependencies": sum(counts) / len(counts) if counts else 0.0,
            "isolated_symbols": sum(
                not self.incoming[n] and not self.outgoing[n] for n in self.nodes
            ),
        }
