from codegraph.analysis import scan_python_files
from codegraph.graph import CodeGraph
from codegraph.pipeline import analyze_path


def test_demo_expected_impact_and_cycles(demo_path) -> None:
    analysis = analyze_path(demo_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    token = next(
        symbol
        for symbol in analysis.symbols.values()
        if symbol.qualified_name == "auth.token.verify_token"
    )
    impacts = graph.traverse(token.id, direction="incoming", depth=2)
    names = {row["symbol"].qualified_name for row in impacts}
    assert "auth.session.login_user" in names
    assert "auth.session.refresh_session" in names
    assert "app.controller.handle_login" in names
    assert "app.controller.unrelated_operation" not in names
    cycle_names = {
        analysis.symbols[node].qualified_name
        for component in graph.strongly_connected_components(("IMPORTS",))
        for node in component
    }
    assert {"architecture.cycle_a", "architecture.cycle_b"} <= cycle_names


def test_aliases_and_methods_resolve(demo_path) -> None:
    analysis = analyze_path(demo_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    session = next(
        s for s in analysis.symbols.values() if s.qualified_name == "auth.session.Session.validate"
    )
    targets = {
        analysis.symbols[edge.target].qualified_name
        for edge in graph.outgoing[session.id]
        if edge.kind == "CALLS"
    }
    assert "auth.session.SessionBase.active" in targets
    assert "auth.token.verify_token" in targets
    controller = next(
        s for s in analysis.symbols.values() if s.qualified_name == "app.controller.handle_login"
    )
    assert any(
        edge.kind == "CALLS"
        and analysis.symbols[edge.target].qualified_name == "auth.session.login_user"
        for edge in graph.outgoing[controller.id]
    )


def test_duplicate_definitions_are_not_guessed(tmp_path) -> None:
    (tmp_path / "module.py").write_text(
        "def same(): return 1\ndef same(): return 2\ndef caller(): return same()\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    caller = next(s for s in analysis.symbols.values() if s.name == "caller")
    graph = CodeGraph(analysis.symbols, analysis.edges)
    assert not [edge for edge in graph.outgoing[caller.id] if edge.kind == "CALLS"]
    assert any(w.kind == "UNRESOLVED_CALL" for w in analysis.warnings)


def test_syntax_error_isolated_to_file(tmp_path) -> None:
    (tmp_path / "broken.py").write_text("def unfinished(:", encoding="utf-8")
    (tmp_path / "ok.py").write_text("def valid(): return True", encoding="utf-8")
    analysis = analyze_path(tmp_path)
    assert any(w.file_path == "broken.py" and w.kind == "PARSE_ERROR" for w in analysis.warnings)
    assert any(symbol.name == "valid" for symbol in analysis.symbols.values())


def test_parameters_and_nested_scopes_shadow_module_names(tmp_path) -> None:
    (tmp_path / "module.py").write_text(
        "def helper(): return True\n"
        "def caller(helper): return helper()\n"
        "def outer():\n"
        "    def local(): return True\n"
        "    return local()\n"
        "def unrelated(): return local()\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    caller = next(s for s in analysis.symbols.values() if s.name == "caller")
    outer = next(s for s in analysis.symbols.values() if s.name == "outer")
    unrelated = next(s for s in analysis.symbols.values() if s.name == "unrelated")
    assert not [edge for edge in graph.outgoing[caller.id] if edge.kind == "CALLS"]
    assert [
        analysis.symbols[edge.target].name
        for edge in graph.outgoing[outer.id]
        if edge.kind == "CALLS"
    ] == ["local"]
    assert not [edge for edge in graph.outgoing[unrelated.id] if edge.kind == "CALLS"]


def test_exception_handler_binding_shadows_module_name(tmp_path) -> None:
    (tmp_path / "module.py").write_text(
        "def helper(): return True\n"
        "def caller():\n"
        "    try: raise ValueError()\n"
        "    except ValueError as helper: pass\n"
        "    return helper()\n",
        encoding="utf-8",
    )

    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    caller = next(symbol for symbol in analysis.symbols.values() if symbol.name == "caller")

    assert not [edge for edge in graph.outgoing[caller.id] if edge.kind == "CALLS"]
    assert any(
        warning.kind == "UNRESOLVED_CALL" and "local binding" in warning.message
        for warning in analysis.warnings
    )


def test_decorator_and_default_argument_calls_are_not_function_calls(tmp_path) -> None:
    (tmp_path / "module.py").write_text(
        "def setup(): return True\n@setup()\ndef target(value=setup()): return value\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    target = next(s for s in analysis.symbols.values() if s.name == "target")
    graph = CodeGraph(analysis.symbols, analysis.edges)
    assert not [edge for edge in graph.outgoing[target.id] if edge.kind == "CALLS"]


def test_two_calls_preserve_each_evidence_line(tmp_path) -> None:
    (tmp_path / "module.py").write_text(
        "def leaf(): return True\ndef root():\n    leaf()\n    leaf()\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    caller = next(s for s in analysis.symbols.values() if s.name == "root")
    edges = [edge for edge in graph.outgoing[caller.id] if edge.kind == "CALLS"]
    assert [edge.line for edge in edges] == [3, 4]


def test_function_complexity_metrics_are_persisted_in_analysis(tmp_path) -> None:
    (tmp_path / "module.py").write_text(
        "def measure(value):\n"
        "    if value:\n"
        "        while value:\n"
        "            return True\n"
        "    return False\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    function = next(symbol for symbol in analysis.symbols.values() if symbol.name == "measure")
    assert analysis.metrics[function.id] == {
        "lines": 5.0,
        "functions": 1.0,
        "classes": 0.0,
        "branches": 2.0,
        "max_nesting": 2.0,
        "approx_cyclomatic": 3.0,
        "parameters": 1.0,
        "function_length": 5.0,
    }


def test_module_alias_instance_and_super_calls_resolve(tmp_path) -> None:
    (tmp_path / "module.py").write_text(
        "import module as local_module\n"
        "class Parent:\n"
        "    def work(self): return True\n"
        "class Child(Parent):\n"
        "    def run(self): return super().work()\n"
        "def factory(): return True\n"
        "def caller():\n"
        "    instance = Child()\n"
        "    return instance.run() and local_module.factory()\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    caller = next(symbol for symbol in analysis.symbols.values() if symbol.name == "caller")
    child_run = next(
        symbol
        for symbol in analysis.symbols.values()
        if symbol.qualified_name == "module.Child.run"
    )
    caller_targets = {
        analysis.symbols[edge.target].qualified_name
        for edge in graph.outgoing[caller.id]
        if edge.kind == "CALLS"
    }
    method_targets = {
        analysis.symbols[edge.target].qualified_name
        for edge in graph.outgoing[child_run.id]
        if edge.kind == "CALLS"
    }
    assert "module.Child.run" in caller_targets
    assert "module.factory" in caller_targets
    assert "module.Parent.work" in method_targets


def test_function_local_import_does_not_leak_to_module_scope(tmp_path) -> None:
    (tmp_path / "target.py").write_text("def entry(): return True\n", encoding="utf-8")
    (tmp_path / "caller.py").write_text(
        "from target import entry\n"
        "def local():\n"
        "    from target import entry\n"
        "    return entry()\n"
        "def unrelated(): return entry()\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    local = next(symbol for symbol in analysis.symbols.values() if symbol.name == "local")
    unrelated = next(symbol for symbol in analysis.symbols.values() if symbol.name == "unrelated")
    entry = next(
        symbol for symbol in analysis.symbols.values() if symbol.qualified_name == "target.entry"
    )
    assert not [
        edge
        for edge in graph.outgoing[local.id]
        if edge.kind == "CALLS" and edge.target == entry.id
    ]
    assert any(
        edge.kind == "CALLS" and edge.target == entry.id for edge in graph.outgoing[unrelated.id]
    )
    assert any(warning.kind == "SCOPED_IMPORT" for warning in analysis.warnings)


def test_src_root_and_relative_import_resolution(tmp_path) -> None:
    (tmp_path / "src/pkg/sub").mkdir(parents=True)
    (tmp_path / "src/pkg/__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src/pkg/sub/__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "src/pkg/common.py").write_text("def helper(): return True\n", encoding="utf-8")
    (tmp_path / "src/pkg/sub/client.py").write_text(
        "from ..common import helper\ndef caller(): return helper()\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    caller = next(symbol for symbol in analysis.symbols.values() if symbol.name == "caller")
    assert any(
        edge.kind == "CALLS" and analysis.symbols[edge.target].qualified_name == "pkg.common.helper"
        for edge in graph.outgoing[caller.id]
    )
    assert any(
        edge.kind == "IMPORTS"
        for edge in graph.outgoing[
            next(
                symbol.id
                for symbol in analysis.symbols.values()
                if symbol.qualified_name == "pkg.sub.client"
            )
        ]
    )


def test_relative_import_beyond_package_root_is_not_resolved(tmp_path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "target.py").write_text("def run(): return True\n", encoding="utf-8")
    (tmp_path / "pkg/mod.py").write_text(
        "from ....target import run\ndef caller(): return run()\n",
        encoding="utf-8",
    )

    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    caller = next(symbol for symbol in analysis.symbols.values() if symbol.name == "caller")

    assert not [edge for edge in graph.outgoing[caller.id] if edge.kind == "CALLS"]
    assert any(warning.kind == "INVALID_RELATIVE_IMPORT" for warning in analysis.warnings)


def test_ambiguous_module_roots_are_not_resolved(tmp_path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "shared.py").write_text("def run(): return 1\n", encoding="utf-8")
    (tmp_path / "src/shared.py").write_text("def run(): return 2\n", encoding="utf-8")
    (tmp_path / "caller.py").write_text(
        "from shared import run\ndef caller(): return run()\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    caller = next(symbol for symbol in analysis.symbols.values() if symbol.name == "caller")
    assert not [edge for edge in graph.outgoing[caller.id] if edge.kind == "CALLS"]
    assert any(warning.kind == "AMBIGUOUS_IMPORT" for warning in analysis.warnings)


def test_member_import_from_ambiguous_module_roots_is_not_resolved(tmp_path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "shared.py").write_text("def run(): return True\n", encoding="utf-8")
    (tmp_path / "src/shared.py").write_text("", encoding="utf-8")
    (tmp_path / "caller.py").write_text(
        "from shared import run\ndef caller(): return run()\n",
        encoding="utf-8",
    )

    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    caller = next(symbol for symbol in analysis.symbols.values() if symbol.name == "caller")

    assert not [edge for edge in graph.outgoing[caller.id] if edge.kind == "CALLS"]
    assert any(warning.kind == "AMBIGUOUS_IMPORT" for warning in analysis.warnings)


def test_aliased_base_and_star_import_are_conservative(tmp_path) -> None:
    (tmp_path / "base.py").write_text(
        "class Parent:\n    def work(self): return True\n",
        encoding="utf-8",
    )
    (tmp_path / "child.py").write_text(
        "from base import Parent as Base\n"
        "class Child(Base):\n"
        "    def run(self): return super().work()\n",
        encoding="utf-8",
    )
    (tmp_path / "star.py").write_text(
        "from base import *\ndef caller(): return work()\n",
        encoding="utf-8",
    )
    analysis = analyze_path(tmp_path)
    graph = CodeGraph(analysis.symbols, analysis.edges)
    child = next(symbol for symbol in analysis.symbols.values() if symbol.name == "Child")
    assert any(
        edge.kind == "INHERITS" and analysis.symbols[edge.target].qualified_name == "base.Parent"
        for edge in graph.outgoing[child.id]
    )
    caller = next(
        symbol for symbol in analysis.symbols.values() if symbol.qualified_name == "star.caller"
    )
    assert not [edge for edge in graph.outgoing[caller.id] if edge.kind == "CALLS"]
    assert any(warning.kind == "UNRESOLVED_CALL" for warning in analysis.warnings)


def test_scanner_enforces_file_and_count_limits(tmp_path) -> None:
    (tmp_path / "small.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "large.py").write_text("x = " + "1" * 100, encoding="utf-8")
    files, warnings = scan_python_files(
        tmp_path, max_files=1, max_file_bytes=20, max_total_bytes=20
    )
    assert len(files) == 1
    assert any(warning.kind in {"FILE_LIMIT", "SCAN_LIMIT"} for warning in warnings)
