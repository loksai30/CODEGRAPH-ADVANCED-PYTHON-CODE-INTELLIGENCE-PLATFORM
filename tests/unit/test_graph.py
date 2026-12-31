from codegraph.graph import CodeGraph
from codegraph.models import Edge, Symbol


def _symbol(name: str) -> Symbol:
    return Symbol(name, name, name, "FUNCTION", "demo", "demo.py", 1, 2)


def test_impact_depth_paths_and_relationship_filter() -> None:
    nodes = {name: _symbol(name) for name in "abcd"}
    edges = [
        Edge("a", "b", "CALLS", "demo.py", 2),
        Edge("b", "c", "CALLS", "demo.py", 3),
        Edge("c", "d", "IMPORTS", "demo.py", 4),
    ]
    graph = CodeGraph(nodes, edges)
    assert [row["symbol"].id for row in graph.traverse("c", direction="incoming", depth=1)] == ["b"]
    assert {row["symbol"].id for row in graph.traverse("c", direction="incoming", depth=2)} == {
        "a",
        "b",
    }
    assert graph.shortest_path("a", "c") == ["a", "b", "c"]
    assert graph.shortest_path("a", "d") is None


def test_tarjan_detects_only_cycles() -> None:
    nodes = {name: _symbol(name) for name in "abc"}
    graph = CodeGraph(
        nodes,
        [
            Edge("a", "b", "IMPORTS", "x", 1),
            Edge("b", "a", "IMPORTS", "x", 2),
            Edge("b", "c", "IMPORTS", "x", 3),
        ],
    )
    assert graph.strongly_connected_components() == [["a", "b"]]


def test_graph_rejects_missing_endpoint() -> None:
    import pytest

    with pytest.raises(ValueError, match="endpoint"):
        CodeGraph({"a": _symbol("a")}, [Edge("a", "missing", "CALLS", "x", 1)])


def test_tarjan_handles_deep_graph_without_python_recursion(tmp_path) -> None:
    count = 1200
    nodes = {str(index): _symbol(str(index)) for index in range(count)}
    edges = [Edge(str(index), str(index + 1), "IMPORTS", "x", index) for index in range(count - 1)]
    graph = CodeGraph(nodes, edges)
    assert graph.strongly_connected_components() == []
