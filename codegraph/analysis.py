from __future__ import annotations

import ast
import hashlib
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import Symbol, Warning

MAX_SCAN_FILES = 5000
MAX_SOURCE_FILE_BYTES = 2 * 1024 * 1024
MAX_SCAN_BYTES = 100 * 1024 * 1024
MAX_SCAN_DEPTH = 32


@dataclass
class ImportBinding:
    local_name: str
    module: str
    member: str | None
    line: int
    level: int = 0
    scope_id: str | None = None


@dataclass
class CallSite:
    caller_id: str
    expression: ast.expr
    line: int


@dataclass
class ParsedFile:
    path: str
    module: str
    module_id: str
    tree: ast.Module
    symbols: list[Symbol] = field(default_factory=list)
    imports: list[ImportBinding] = field(default_factory=list)
    calls: list[CallSite] = field(default_factory=list)
    local_names: dict[str, set[str]] = field(default_factory=dict)
    function_nodes: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = field(default_factory=dict)
    hashes: str = ""


def _function_local_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    names = {arg.arg for arg in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]}
    if node.args.vararg:
        names.add(node.args.vararg.arg)
    if node.args.kwarg:
        names.add(node.args.kwarg.arg)
    globals_: set[str] = set()

    class BindingVisitor(ast.NodeVisitor):
        def visit_Name(self, child: ast.Name) -> None:
            if isinstance(child.ctx, (ast.Store, ast.Del)):
                names.add(child.id)

        def visit_Global(self, child: ast.Global) -> None:
            globals_.update(child.names)

        def visit_Nonlocal(self, child: ast.Nonlocal) -> None:
            names.update(child.names)

        def visit_ExceptHandler(self, child: ast.ExceptHandler) -> None:
            if child.name:
                names.add(child.name)
            self.generic_visit(child)

        def visit_FunctionDef(self, child: ast.FunctionDef) -> None:
            if child is node:
                for statement in child.body:
                    self.visit(statement)
            else:
                names.add(child.name)

        def visit_AsyncFunctionDef(self, child: ast.AsyncFunctionDef) -> None:
            if child is node:
                for statement in child.body:
                    self.visit(statement)
            else:
                names.add(child.name)

        def visit_ClassDef(self, child: ast.ClassDef) -> None:
            names.add(child.name)

        def visit_Lambda(self, child: ast.Lambda) -> None:
            return

        def visit_Import(self, child: ast.Import) -> None:
            names.update(alias.asname or alias.name.split(".")[0] for alias in child.names)

        def visit_ImportFrom(self, child: ast.ImportFrom) -> None:
            names.update(alias.asname or alias.name for alias in child.names)

    BindingVisitor().visit(node)
    return names - globals_


def stable_id(*parts: str) -> str:
    raw = "\x1f".join(parts).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]


class _Extractor(ast.NodeVisitor):
    def __init__(self, path: str, module: str, module_id: str, tree: ast.Module):
        self.path = path
        self.module = module
        self.module_id = module_id
        self.tree = tree
        self.symbols: list[Symbol] = []
        self.imports: list[ImportBinding] = []
        self.calls: list[CallSite] = []
        self.local_names: dict[str, set[str]] = {}
        self.function_nodes: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
        self.parent_stack = [module_id]
        self.class_stack: list[str] = []
        self.owner_stack: list[str] = []
        self.ordinals: dict[tuple[str, str, str], int] = {}

    def _add_definition(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef
    ) -> Symbol:
        parent_id = self.parent_stack[-1]
        if isinstance(node, ast.ClassDef):
            kind = "CLASS"
        elif isinstance(node, ast.AsyncFunctionDef):
            kind = "ASYNC_FUNCTION"
        else:
            kind = "FUNCTION"
        decorators = [ast.unparse(d) for d in node.decorator_list]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if "property" in decorators:
                kind = "PROPERTY"
            elif self.owner_stack:
                kind = "NESTED_FUNCTION"
            elif self.class_stack:
                kind = "METHOD"
        scope_key = (parent_id, node.name, kind)
        ordinal = self.ordinals.get(scope_key, 0)
        self.ordinals[scope_key] = ordinal + 1
        parent = next((symbol for symbol in self.symbols if symbol.id == parent_id), None)
        parent_name = parent.qualified_name if parent else self.module
        qualified = f"{parent_name}.{node.name}"
        symbol_id = stable_id(self.path, qualified, kind, str(ordinal))
        returns = getattr(node, "returns", None)
        metadata: dict[str, Any] = {
            "decorators": decorators,
            "docstring": ast.get_docstring(node),
            "returns": ast.unparse(returns) if returns else None,
            "parameters": [],
            "is_test": node.name.startswith("test_"),
        }
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            parameters = [*args.posonlyargs, *args.args]
            if args.vararg:
                parameters.append(args.vararg)
            parameters.extend(args.kwonlyargs)
            if args.kwarg:
                parameters.append(args.kwarg)
            metadata["parameters"] = [arg.arg for arg in parameters]
            metadata["annotations"] = {
                arg.arg: ast.unparse(arg.annotation) for arg in parameters if arg.annotation
            }
        symbol = Symbol(
            id=symbol_id,
            name=node.name,
            qualified_name=qualified,
            kind=kind,
            module=self.module,
            file_path=self.path,
            start_line=node.lineno,
            end_line=getattr(node, "end_lineno", node.lineno),
            parent_id=parent_id,
            metadata=metadata,
        )
        self.symbols.append(symbol)
        return symbol

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.imports.append(
                ImportBinding(
                    alias.asname or alias.name.split(".")[0],
                    alias.name,
                    None,
                    node.lineno,
                    scope_id=self._scope_id(),
                )
            )

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name != "*":
                self.imports.append(
                    ImportBinding(
                        alias.asname or alias.name,
                        node.module or "",
                        alias.name,
                        node.lineno,
                        node.level,
                        self._scope_id(),
                    )
                )
            else:
                self.imports.append(
                    ImportBinding(
                        "*", node.module or "", "*", node.lineno, node.level, self._scope_id()
                    )
                )

    def _scope_id(self) -> str | None:
        if self.owner_stack:
            return self.owner_stack[-1]
        if self.class_stack:
            return self.class_stack[-1]
        return None

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        symbol = self._add_definition(node)
        self.parent_stack.append(symbol.id)
        self.class_stack.append(symbol.id)
        self.generic_visit(node)
        self.class_stack.pop()
        self.parent_stack.pop()

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        symbol = self._add_definition(node)
        self.local_names[symbol.id] = _function_local_names(node)
        self.function_nodes[symbol.id] = node
        self.parent_stack.append(symbol.id)
        self.owner_stack.append(symbol.id)
        for statement in node.body:
            self.visit(statement)
        self.owner_stack.pop()
        self.parent_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def visit_Call(self, node: ast.Call) -> None:
        if self.owner_stack:
            self.calls.append(CallSite(self.owner_stack[-1], node.func, node.lineno))
        self.generic_visit(node)


def parse_file(path: Path, relative: str, module: str, content: bytes) -> ParsedFile | Warning:
    digest = hashlib.sha256(content).hexdigest()
    try:
        source = content.decode("utf-8")
        tree = ast.parse(source, filename=relative)
    except (UnicodeDecodeError, SyntaxError) as exc:
        line = getattr(exc, "lineno", None)
        return Warning(relative, line, "PARSE_ERROR", str(exc))
    module_id = stable_id(relative, module, "MODULE")
    extractor = _Extractor(relative, module, module_id, tree)
    extractor.visit(tree)
    module_symbol = Symbol(
        id=module_id,
        name=module.rsplit(".", 1)[-1],
        qualified_name=module,
        kind="MODULE",
        module=module,
        file_path=relative,
        start_line=1,
        end_line=max((getattr(node, "end_lineno", 1) for node in ast.walk(tree)), default=1),
    )
    return ParsedFile(
        relative,
        module,
        module_id,
        tree,
        [module_symbol, *extractor.symbols],
        extractor.imports,
        extractor.calls,
        extractor.local_names,
        extractor.function_nodes,
        digest,
    )


def scan_python_files(
    root: Path,
    *,
    max_files: int = MAX_SCAN_FILES,
    max_file_bytes: int = MAX_SOURCE_FILE_BYTES,
    max_total_bytes: int = MAX_SCAN_BYTES,
    max_depth: int = MAX_SCAN_DEPTH,
) -> tuple[list[tuple[Path, str, str]], list[Warning]]:
    root = root.resolve(strict=True)
    roots = [root]
    source_root = root / "src"
    if source_root.is_dir() and not source_root.is_symlink():
        roots.insert(0, source_root)
    ignored = {".git", ".venv", "venv", "__pycache__", "node_modules", ".tox"}
    files: list[tuple[Path, str, str]] = []
    warnings: list[Warning] = []
    total_bytes = 0
    names: dict[str, int] = {}
    for import_root in roots:
        for current, dirs, filenames in os.walk(import_root, followlinks=False):
            current_path = Path(current)
            depth = len(current_path.relative_to(import_root).parts)
            has_child_directories = bool(dirs)
            if import_root == root:
                dirs[:] = [d for d in dirs if d != "src"]
            dirs[:] = (
                sorted(
                    d
                    for d in dirs
                    if d not in ignored
                    and not d.startswith(".")
                    and not (current_path / d).is_symlink()
                )
                if depth < max_depth
                else []
            )
            if depth >= max_depth and has_child_directories:
                warnings.append(
                    Warning(
                        str(current_path.relative_to(root)),
                        None,
                        "SCAN_LIMIT",
                        "Directory depth limit reached",
                    )
                )
            for filename in sorted(filenames):
                path = current_path / filename
                if path.suffix != ".py" or path.is_symlink():
                    continue
                relative = path.relative_to(root).as_posix()
                try:
                    file_stat = path.stat(follow_symlinks=False)
                except OSError as exc:
                    warnings.append(Warning(relative, None, "READ_ERROR", str(exc)))
                    continue
                if not stat.S_ISREG(file_stat.st_mode):
                    warnings.append(
                        Warning(relative, None, "UNSUPPORTED_FILE", "Source is not a regular file")
                    )
                    continue
                size = file_stat.st_size
                if size > max_file_bytes:
                    warnings.append(
                        Warning(
                            relative, None, "FILE_LIMIT", f"Source exceeds {max_file_bytes} bytes"
                        )
                    )
                    continue
                if len(files) >= max_files or total_bytes + size > max_total_bytes:
                    warnings.append(
                        Warning(
                            relative, None, "SCAN_LIMIT", "Source file or total byte limit reached"
                        )
                    )
                    return sorted(files), warnings
                relative_to_import = path.relative_to(import_root)
                parts = list(relative_to_import.with_suffix("").parts)
                if parts[-1] == "__init__":
                    parts.pop()
                module = ".".join(parts) or path.parent.name
                names[module] = names.get(module, 0) + 1
                files.append((path, relative, module))
                total_bytes += size
    for module, count in names.items():
        if count > 1:
            warnings.append(
                Warning(
                    "",
                    None,
                    "AMBIGUOUS_MODULE",
                    f"Module {module!r} exists in multiple import roots",
                )
            )
    return sorted(files, key=lambda item: item[1]), warnings


def complexity_for(tree: ast.AST) -> dict[str, float]:
    branches = 0
    max_nesting = 0

    def visit(node: ast.AST, nesting: int) -> None:
        nonlocal branches, max_nesting
        if node is not tree and isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            return
        if isinstance(
            node,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.IfExp,
                ast.ExceptHandler,
                ast.comprehension,
            ),
        ):
            branches += 1
            nesting += 1
            max_nesting = max(max_nesting, nesting)
        for child in ast.iter_child_nodes(node):
            visit(child, nesting)

    visit(tree, 0)
    functions = (
        1
        if isinstance(tree, (ast.FunctionDef, ast.AsyncFunctionDef))
        else sum(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) for node in ast.walk(tree)
        )
    )
    classes = sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree))
    lines = max((getattr(node, "end_lineno", 1) for node in ast.walk(tree)), default=1)
    return {
        "lines": float(lines),
        "functions": float(functions),
        "classes": float(classes),
        "branches": float(branches),
        "max_nesting": float(max_nesting),
        "approx_cyclomatic": float(branches + 1),
    }
