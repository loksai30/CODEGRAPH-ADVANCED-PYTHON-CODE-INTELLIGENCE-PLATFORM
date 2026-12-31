# Limitations

CodeGraph is a static, syntax-based analyzer. A reported edge means the source
contains a supported syntactic relationship; absence of an edge is not proof
that runtime behavior cannot create one.

- Dynamic imports, reflection, `getattr`, monkey-patching, plugin registries,
  dependency injection and complex callbacks are unresolved.
- Name binding is lexical and conservative, not a complete implementation of
  Python's runtime scope, descriptor, metaclass or import semantics.
- Duplicate same-scope definitions are assigned distinct IDs, but calls to an
  ambiguous duplicated name are left unresolved.
- Import roots and `src/` layout handling are intentionally simple. Namespace
  packages, import hooks, generated modules and unusual packaging layouts may
  remain unresolved.
- Only supported internal imports are graphed. Standard-library and
  third-party modules are not indexed or expanded.
- Inheritance is resolved only when the base class is uniquely identifiable.
  Complex MRO behavior is not modeled.
- Test recommendations use direct test-call evidence and imported affected
  modules; they are candidates, not proof of coverage or a complete test plan.
- "Potentially unused" is a manual-review hint. Public exports, command-line
  entry points, framework callbacks and runtime references may not have
  incoming static edges.
- Current scans parse every selected Python file; file hashes are stored, but a
  cross-file incremental cache is not implemented.
- Snapshot comparison identifies stable-ID and canonical relationship changes.
  It does not infer renames or perform semantic diffing.
- The UI is a single-user local application. It has no authentication,
  multi-user isolation, background task queue, or collaborative editing.
- Plotly graphs are deliberately limited to focused symbol neighborhoods;
  they are not intended to render all relationships in very large repositories.
- GitHub intake supports public GitHub URLs only; API rate limits and public
  network availability can prevent imports.
- Static analysis does not prove security, correctness, runtime reachability or
  test completeness. Never treat its output as a replacement for tests or code
  review.
- Complexity values are lightweight AST approximations: branches are counted
  from syntax, and nesting excludes nested function/class bodies. They are
  directional review aids, not exact language-independent metrics.
