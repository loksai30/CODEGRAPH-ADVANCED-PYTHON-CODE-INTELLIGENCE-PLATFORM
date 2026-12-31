from __future__ import annotations

import ast
import builtins
import os
import stat
import sys
import time
from pathlib import Path

from .analysis import (
    MAX_SCAN_BYTES,
    MAX_SOURCE_FILE_BYTES,
    ImportBinding,
    ParsedFile,
    complexity_for,
    parse_file,
    scan_python_files,
    stable_id,
)
from .models import Analysis, Edge, Symbol, Warning


def _relative_import(source: ParsedFile, binding: ImportBinding) -> str | None:
    if binding.level == 0:
        return binding.module
    parts = source.module.split(".")
    if Path(source.path).name == "__init__.py":
        package = parts
    else:
        package = parts[:-1]
    if binding.level > len(package):
        return None
    keep = max(0, len(package) - binding.level + 1)
    return (
        ".".join([*package[:keep], *binding.module.split(".")])
        if binding.module
        else ".".join(package[:keep])
    )


def analyze_path(root: str | Path) -> Analysis:
    started = time.perf_counter()
    root_path = Path(root).resolve(strict=True)
    if not root_path.is_dir():
        raise ValueError(f"Not a directory: {root_path}")
    repository = root_path.name
    repository_id = stable_id(str(root_path), "REPOSITORY")
    repo_symbol = Symbol(repository_id, repository, repository, "REPOSITORY", repository, "", 0, 0)
    analysis = Analysis(
        repository=repository, root=str(root_path), symbols={repository_id: repo_symbol}
    )
    scanned, scan_warnings = scan_python_files(root_path)
    analysis.warnings.extend(scan_warnings)
    files: list[ParsedFile] = []
    module_candidates: dict[str, list[str]] = {}
    modules_by_id: dict[str, ParsedFile] = {}
    actual_read_bytes = 0
    for path, relative, module_name in scanned:
        try:
            descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(descriptor, "rb") as source:
                if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                    analysis.warnings.append(
                        Warning(relative, None, "UNSUPPORTED_FILE", "Source is not a regular file")
                    )
                    continue
                content = source.read(MAX_SOURCE_FILE_BYTES + 1)
        except OSError as exc:
            analysis.warnings.append(Warning(relative, None, "READ_ERROR", str(exc)))
            continue
        if len(content) > MAX_SOURCE_FILE_BYTES:
            analysis.warnings.append(
                Warning(relative, None, "FILE_LIMIT", "Source grew beyond the file size limit")
            )
            continue
        actual_read_bytes += len(content)
        if actual_read_bytes > MAX_SCAN_BYTES:
            analysis.warnings.append(
                Warning(relative, None, "SCAN_LIMIT", "Total source bytes exceed the scan limit")
            )
            break
        parsed = parse_file(path, relative, module_name, content)
        if isinstance(parsed, Warning):
            analysis.warnings.append(parsed)
            continue
        files.append(parsed)
        modules_by_id[parsed.module_id] = parsed
        module_candidates.setdefault(module_name, []).append(parsed.module_id)
        analysis.hashes[relative] = parsed.hashes
        analysis.symbols.update({symbol.id: symbol for symbol in parsed.symbols})
        parsed_symbols = {symbol.id: symbol for symbol in parsed.symbols}
        analysis.metrics[parsed.module_id] = complexity_for(parsed.tree)
        for symbol_id, function_node in parsed.function_nodes.items():
            metrics = complexity_for(function_node)
            metrics["parameters"] = float(
                len(parsed_symbols[symbol_id].metadata.get("parameters", []))
            )
            metrics["function_length"] = float(
                (function_node.end_lineno or function_node.lineno) - function_node.lineno + 1
            )
            analysis.metrics[symbol_id] = metrics
        analysis.edges.append(
            Edge(
                repository_id,
                parsed.module_id,
                "CONTAINS",
                relative,
                1,
                explanation="Repository contains module",
            )
        )

    symbol_names: dict[tuple[str, str], list[Symbol]] = {}
    for symbol in analysis.symbols.values():
        if symbol.kind not in {"REPOSITORY", "MODULE"}:
            symbol_names.setdefault((symbol.module, symbol.name), []).append(symbol)
        if symbol.parent_id and symbol.parent_id in analysis.symbols:
            analysis.edges.append(
                Edge(symbol.parent_id, symbol.id, "CONTAINS", symbol.file_path, symbol.start_line)
            )

    imported_targets: dict[str, dict[str, str]] = {}
    module_by_id = {item.module_id: item for item in files}
    for item in files:
        bindings: dict[str, str] = {}
        for binding in item.imports:
            if binding.scope_id is not None:
                analysis.warnings.append(
                    Warning(
                        item.path,
                        binding.line,
                        "SCOPED_IMPORT",
                        "Import inside a class or function is not resolved",
                    )
                )
                continue
            resolved_module = _relative_import(item, binding)
            if resolved_module is None:
                analysis.warnings.append(
                    Warning(
                        item.path,
                        binding.line,
                        "INVALID_RELATIVE_IMPORT",
                        "Relative import traverses beyond the package root",
                    )
                )
                continue
            candidates = module_candidates.get(resolved_module, [])
            if binding.member and binding.member != "*":
                if len(candidates) > 1:
                    analysis.warnings.append(
                        Warning(
                            item.path,
                            binding.line,
                            "AMBIGUOUS_IMPORT",
                            f"Module {resolved_module!r} exists in multiple roots",
                        )
                    )
                    continue
                member_candidates = symbol_names.get((resolved_module, binding.member), [])
                if len(member_candidates) == 1:
                    target_symbol: Symbol | None = member_candidates[0]
                elif len(member_candidates) > 1:
                    analysis.warnings.append(
                        Warning(
                            item.path,
                            binding.line,
                            "AMBIGUOUS_IMPORT",
                            f"Import {binding.member!r} has multiple targets",
                        )
                    )
                    continue
                else:
                    submodule_candidates = module_candidates.get(
                        f"{resolved_module}.{binding.member}", []
                    )
                    target_symbol = (
                        analysis.symbols[submodule_candidates[0]]
                        if len(submodule_candidates) == 1
                        else None
                    )
                if target_symbol is None:
                    if (
                        len(candidates) > 1
                        or len(module_candidates.get(f"{resolved_module}.{binding.member}", [])) > 1
                    ):
                        warning_kind = "AMBIGUOUS_IMPORT"
                        reason = "Ambiguous import"
                    elif resolved_module.split(".", 1)[0] in sys.stdlib_module_names:
                        warning_kind = "STANDARD_LIBRARY_IMPORT"
                        reason = "Standard-library import"
                    elif candidates:
                        warning_kind = "UNRESOLVED_IMPORT"
                        reason = "Unresolved internal import"
                    else:
                        warning_kind = "EXTERNAL_IMPORT"
                        reason = "External import"
                    analysis.warnings.append(
                        Warning(
                            item.path,
                            binding.line,
                            warning_kind,
                            f"{reason}: {resolved_module}.{binding.member}",
                        )
                    )
                    continue
                bindings[binding.local_name] = target_symbol.id
                target_module_ids = module_candidates.get(target_symbol.module, [])
                if len(target_module_ids) == 1:
                    analysis.edges.append(
                        Edge(
                            item.module_id,
                            target_module_ids[0],
                            "IMPORTS",
                            item.path,
                            binding.line,
                            explanation=f"Imports {resolved_module}.{binding.member}",
                        )
                    )
            elif len(candidates) == 1:
                bindings[binding.local_name] = candidates[0]
                analysis.edges.append(
                    Edge(
                        item.module_id,
                        candidates[0],
                        "IMPORTS",
                        item.path,
                        binding.line,
                        explanation=f"Imports module {resolved_module}",
                    )
                )
            elif len(candidates) > 1:
                analysis.warnings.append(
                    Warning(
                        item.path,
                        binding.line,
                        "AMBIGUOUS_IMPORT",
                        f"Module {resolved_module!r} exists in multiple roots",
                    )
                )
            else:
                root_module = resolved_module.split(".", 1)[0]
                if root_module in sys.stdlib_module_names:
                    analysis.warnings.append(
                        Warning(
                            item.path,
                            binding.line,
                            "STANDARD_LIBRARY_IMPORT",
                            f"Standard-library import: {resolved_module}",
                        )
                    )
                    continue
                analysis.warnings.append(
                    Warning(
                        item.path,
                        binding.line,
                        "EXTERNAL_IMPORT",
                        f"Import is not in this repository: {resolved_module}",
                    )
                )
        imported_targets[item.module_id] = bindings

    classes = [symbol for symbol in analysis.symbols.values() if symbol.kind == "CLASS"]
    class_by_id = {symbol.id: symbol for symbol in classes}
    for item in files:
        for node in ast.walk(item.tree):
            if not isinstance(node, ast.ClassDef):
                continue
            owner_candidates = symbol_names.get((item.module, node.name), [])
            owner_candidates = [symbol for symbol in owner_candidates if symbol.kind == "CLASS"]
            if len(owner_candidates) != 1:
                continue
            owner = owner_candidates[0]
            for base in node.bases:
                name = base.id if isinstance(base, ast.Name) else None
                if not name:
                    continue
                targets = [
                    symbol
                    for symbol in classes
                    if symbol.module == item.module and symbol.name == name
                ]
                imported_id = imported_targets[item.module_id].get(name)
                if imported_id in class_by_id:
                    targets = [class_by_id[imported_id]]
                if len(targets) == 1:
                    analysis.edges.append(
                        Edge(
                            owner.id,
                            targets[0].id,
                            "INHERITS",
                            item.path,
                            node.lineno,
                            explanation=f"{owner.name} derives from {targets[0].name}",
                        )
                    )

    def enclosing_class(symbol_id: str) -> Symbol | None:
        current = analysis.symbols.get(symbol_id)
        while current and current.parent_id:
            current = analysis.symbols.get(current.parent_id)
            if current and current.kind == "CLASS":
                return current
        return None

    class_parents: dict[str, list[str]] = {}
    for edge in analysis.edges:
        if edge.kind == "INHERITS":
            class_parents.setdefault(edge.source, []).append(edge.target)

    def inherited_methods(klass: Symbol, name: str, seen: set[str] | None = None) -> list[Symbol]:
        seen = seen or set()
        if klass.id in seen:
            return []
        seen.add(klass.id)
        direct = [
            symbol
            for symbol in analysis.symbols.values()
            if symbol.parent_id == klass.id
            and symbol.name == name
            and symbol.kind in {"METHOD", "PROPERTY"}
        ]
        if direct:
            return direct
        inherited: list[Symbol] = []
        for parent_id in class_parents.get(klass.id, []):
            parent = class_by_id.get(parent_id)
            if parent:
                inherited.extend(inherited_methods(parent, name, seen))
        return inherited

    def resolve_call(
        item: ParsedFile, caller: Symbol, expression: ast.expr, call_line: int
    ) -> tuple[Symbol | None, str]:
        bindings = imported_targets[item.module_id]
        local_names = item.local_names.get(caller.id, set())
        has_wildcard_import = any(
            binding.scope_id is None and binding.member == "*" for binding in item.imports
        )
        if isinstance(expression, ast.Name):
            ancestors: set[str] = set()
            scope_ids = {caller.id}
            parent_id = caller.parent_id
            while parent_id:
                ancestors.add(parent_id)
                scope_ids.add(parent_id)
                parent = analysis.symbols.get(parent_id)
                parent_id = parent.parent_id if parent else None
            candidates = symbol_names.get((item.module, expression.id), [])
            nested_candidates = [
                symbol
                for symbol in candidates
                if symbol.kind == "NESTED_FUNCTION" and symbol.parent_id in scope_ids
            ]
            if len(nested_candidates) == 1:
                return nested_candidates[0], "lexically visible nested function"
            if expression.id in local_names or any(
                expression.id in item.local_names.get(scope_id, set()) for scope_id in ancestors
            ):
                return None, "name is a local binding, parameter, or shadowed import"
            target_id = bindings.get(expression.id)
            if target_id in analysis.symbols and analysis.symbols[target_id].kind not in {
                "MODULE",
                "REPOSITORY",
            }:
                return analysis.symbols[target_id], "import binding"
            if has_wildcard_import:
                return None, "wildcard import may shadow this name"
            candidates = [
                symbol
                for symbol in candidates
                if (
                    symbol.kind in {"FUNCTION", "ASYNC_FUNCTION"}
                    and symbol.parent_id == item.module_id
                )
            ]
            if len(candidates) == 1:
                return candidates[0], "unique same-module name"
            if hasattr(builtins, expression.id):
                return None, "external builtin call"
            return None, "name is unresolved or ambiguous"
        if isinstance(expression, ast.Attribute):
            if isinstance(expression.value, ast.Name):
                base_name = expression.value.id
                if base_name in {"self", "cls"}:
                    klass = enclosing_class(caller.id)
                    methods = inherited_methods(klass, expression.attr) if klass else []
                    return (
                        (methods[0], "class-local or inherited method")
                        if len(methods) == 1
                        else (None, "method is unresolved")
                    )
                base_id = None if base_name in local_names else bindings.get(base_name)
                module = module_by_id.get(base_id or "")
                if module:
                    candidates = symbol_names.get((module.module, expression.attr), [])
                    return (
                        (candidates[0], "module alias")
                        if len(candidates) == 1
                        else (None, "module member is unresolved")
                    )
                function_node = next(
                    (
                        node
                        for node in ast.walk(item.tree)
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and node.lineno == caller.start_line
                        and node.name == caller.name
                    ),
                    None,
                )
                object_types: dict[str, set[str]] = {}
                if function_node:
                    for statement in function_node.body:
                        if (
                            isinstance(statement, ast.Assign)
                            and statement.lineno < call_line
                            and isinstance(statement.value, ast.Call)
                            and isinstance(statement.value.func, ast.Name)
                            and len(statement.targets) == 1
                            and isinstance(statement.targets[0], ast.Name)
                        ):
                            object_types.setdefault(statement.targets[0].id, set()).add(
                                statement.value.func.id
                            )
                class_names = object_types.get(base_name, set())
                parameters = set(caller.metadata.get("parameters", []))
                if base_name in parameters:
                    return None, "instance type is shadowed by a parameter"
                if len(class_names) == 1:
                    class_name = next(iter(class_names))
                    owners = [
                        s for s in classes if s.module == item.module and s.name == class_name
                    ]
                    methods = [
                        s
                        for s in analysis.symbols.values()
                        if len(owners) == 1
                        and s.parent_id == owners[0].id
                        and s.name == expression.attr
                    ]
                    return (
                        (methods[0], "unambiguous constructed instance")
                        if len(methods) == 1
                        else (None, "instance method is unresolved")
                    )
                if base_name in local_names:
                    return None, "attribute base is a local value with unknown type"
            if (
                isinstance(expression.value, ast.Call)
                and isinstance(expression.value.func, ast.Name)
                and expression.value.func.id == "super"
            ):
                klass = enclosing_class(caller.id)
                inherited = []
                if klass:
                    for parent_id in class_parents.get(klass.id, []):
                        parent = class_by_id.get(parent_id)
                        if parent:
                            inherited.extend(inherited_methods(parent, expression.attr))
                return (
                    (inherited[0], "super method")
                    if len(inherited) == 1
                    else (None, "super target is unresolved")
                )
            return None, "attribute dispatch is unresolved"
        return None, "dynamic call expression is unresolved"

    for item in files:
        for call in item.calls:
            caller = analysis.symbols[call.caller_id]
            resolved_symbol, explanation = resolve_call(item, caller, call.expression, call.line)
            if resolved_symbol is None:
                warning_kind = (
                    "EXTERNAL_CALL" if explanation.startswith("external ") else "UNRESOLVED_CALL"
                )
                analysis.warnings.append(
                    Warning(
                        item.path,
                        call.line,
                        warning_kind,
                        f"{ast.unparse(call.expression)}(): {explanation}",
                    )
                )
                continue
            analysis.edges.append(
                Edge(
                    caller.id,
                    resolved_symbol.id,
                    "CALLS",
                    item.path,
                    call.line,
                    explanation=explanation,
                )
            )
            if caller.metadata.get("is_test"):
                analysis.edges.append(
                    Edge(
                        caller.id,
                        resolved_symbol.id,
                        "TESTS",
                        item.path,
                        call.line,
                        explanation="Test function directly calls symbol",
                    )
                )
    analysis.metrics["scan"] = {
        "files": float(len(scanned)),
        "parsed_files": float(len(files)),
        "symbols": float(len(analysis.symbols)),
        "edges": float(len(analysis.edges)),
        "duration_seconds": time.perf_counter() - started,
    }
    return analysis
