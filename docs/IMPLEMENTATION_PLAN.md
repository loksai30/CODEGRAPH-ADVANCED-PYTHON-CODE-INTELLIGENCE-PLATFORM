# Implementation plan and pre-coding validation

## Environment and repository inspection

- Repository starts as a README-only project with no dependencies or tests.
- Remote `origin/HEAD` resolves to `main`; the checked-out `main` is synchronized.
- Runtime is Python 3.12.3; at least 9.5 GiB is available on the workspace volume.
- Python application dependencies and test tools were not preinstalled.

## Architecture

One Python package provides a deterministic AST pipeline, directed graph,
SQLite-backed snapshots, command-line interface, and Streamlit UI. The parser
never imports inspected code. Core analysis and algorithms use only the standard
library; Streamlit and Plotly are UI dependencies. Repository import is a
separate trust boundary with URL and ZIP validation.

Pipeline: discover `.py` files -> parse independent modules -> extract symbols,
imports, and call sites -> resolve only statically clear names -> build directed
evidence-bearing edges -> persist one complete snapshot transactionally -> query
graph algorithms and reports.

## Feature-to-module mapping and acceptance criteria

| Feature | Purpose / inputs -> outputs | Module and persistence | Tests and acceptance |
|---|---|---|---|
| Local scanner and safe ZIP intake | Project directory or archive -> bounded Python file set | `ingestion/`; repositories/snapshot files | Traversal, symlink, size, malformed ZIP tests; no archive path escapes destination |
| AST symbols, imports, call sites, metrics | Python source text -> symbol records, call/import evidence, warnings | `analysis/`; nodes/files/warnings/metrics | Fixture extraction and syntax-error isolation tests |
| Conservative resolution and graph | Module records -> typed directed edges with locations | `analysis/`, `graph/`; edges | Same-module, import, alias and method examples produce only evidence-supported edges |
| Traversal, impact, paths, cycles, statistics | Graph and node IDs -> paths, upstream impact, SCCs, counts | `graph/`; graph reconstructed from snapshot | Exact depth, reverse-edge direction, recursion/cycle behavior tested |
| SQLite snapshots and rescans | Repository plus scan -> consistent durable snapshot | `storage/`; all analysis tables | Clean initialization, foreign keys, rollback and old-snapshot preservation |
| Snapshot comparison and unused/test candidates | Two snapshots or graph -> structural deltas and labeled recommendations | `intelligence/`; impact reports | Added/removed symbols and cautious candidate labels covered |
| AST complexity metrics | Module/function AST -> line, branch, parameter, nesting, and approximate cyclomatic metrics | `analysis/`; metrics table | Hand-sized conditional/nested function fixture has exact documented values |
| JSON/CSV/Markdown reports | Analysis data -> deterministic downloadable output | `intelligence/` | Valid JSON, expected CSV columns and Markdown evidence tested |
| CLI | Local path/query -> analysis, impact, cycles and export | `cli.py`; shared pipeline | Subprocess smoke tests use real demo input |
| Streamlit product UI | Persisted analysis and user selections -> dashboard, symbol, impact and architecture views | `app.py`, `ui/`; SQLite is source of truth | AppTest startup and demo workflow; changing a control does not trigger reanalysis |
| Reference, limitations and operator docs | Verified behavior -> setup and design guidance | `docs/`, README | Commands correspond to exercised entry points; unsupported behavior explicit |

## Pre-coding design validation

The following checks are recorded before implementation, then verified with
targeted tests and schema/API inspection as features are implemented.

1. **Directions:** `CALLS` is caller -> callee; `IMPORTS` is importing module ->
   imported module; `INHERITS` is child -> parent. Impact walks reverse `CALLS`.
2. **Identity:** IDs derive from repository-relative path, lexical qualified
   name, symbol kind, and same-scope declaration ordinal, not line number, so
   moving a declaration does not change identity; duplicate declarations and
   same-name nested scopes remain distinct. Ambiguous duplicate bindings are
   never selected by a name-only resolver.
3. **Imports:** the selected project root is the explicit repository
   directory. Index root-level modules and `src/` modules as separate import
   roots; do not merge duplicate module names across roots. Resolve relative
   imports from the importing package context. A name with multiple indexed
   targets, unsupported namespace semantics, or no indexed target is
   unresolved/ambiguous. Never fall back to interpreter import paths or execute
   source.
4. **Calls:** collect lexical scope and import bindings, resolve only unique
   local/imported targets or simple `self`/class targets. Ambiguous names and
   dynamic dispatch remain unresolved evidence, not graph edges.
5. **Algorithms:** every traversal takes an explicit relationship-type set.
   Impact BFS follows reverse `CALLS`; callee exploration follows forward
   `CALLS`; import cycles use `IMPORTS`. Tarjan consumes explicit node IDs and
   filtered adjacency and returns SCCs (singletons only when self-looped for
   cycle reports).
6. **Incremental integrity:** reparse changed/new inputs, omit deleted files,
   their symbols, and their evidence, then rebuild cross-file resolution for a
   new immutable snapshot. Commit snapshot rows atomically; failed analysis
   does not replace the latest successful one.
7. **Snapshots:** persist per-snapshot nodes and canonical edges with stable
   IDs. An edge key is `(source, target, type, resolution)`; repeated callsites
   are evidence records on that edge. Compare edge keys, not evidence line
   changes or inferred renames; retain all source locations for display.
8. **Database:** SQLite tables with per-snapshot identity, foreign keys,
   parameterized queries, cascading snapshot deletion, and serialized node/edge
   metadata support all persisted queries without a separate graph database.
9. **UI state:** UI uses persisted snapshot IDs and symbol IDs; explicit
   analyze/import actions perform writes. Search, depth, and page navigation
   read existing results and do not rerun indexing.
10. **Untrusted input:** path containment, archive bounds and links, network
    host validation, timeouts, redirect checks, and no source execution are
    enforced at ingestion boundaries. Local scans skip symlinks, cap recursion
    at 32 directories, scan at most 5,000 Python files, reject source files
    over 2 MiB, and cap total read bytes at 100 MiB.
11. **Determinism:** algorithm inputs and report rows use stable ordering;
    fixtures cover output contracts instead of asserting implementation details.
12. **Compatibility and scope:** Python 3.11+ syntax/stdlib and pinned UI/dev
    dependencies; no graph framework or runtime imports. Explicit exclusions
    stay out of the architecture.

## Independent-review result

The plan was checked against the requested capability set before code was
written. An independent review found gaps in duplicate declaration IDs, edge
comparison/evidence, deleted-file reconciliation, relationship filters, import
root ambiguity, and local scan bounds. The plan was corrected to define those
contracts and manually rechecked against all 15 criteria above before
implementation began. Its scope is reduced to an auditable first implementation: AST
extraction, evidence-backed basic resolution, graph algorithms, SQLite
snapshots, safe ZIP/local intake, basic GitHub archive intake, CLI, reports,
and core Streamlit views are implementable without a second service. General
dynamic call resolution, comprehensive Python binding semantics, deployment
verification across unavailable platforms, and exhaustive reference-product
feature parity cannot be promised by this design. Tests will measure the
implemented behavior; no coverage/performance values are assumed in advance.

## Delivery milestones

1. Core models, parser, conservative resolver and graph algorithms.
2. SQLite pipeline, scanning, safe ingestion and snapshot/report functions.
3. CLI, Streamlit UI, demo and tests.
4. Run targeted/full checks, document actual results and limitations, create a
   feature branch and pull request.
