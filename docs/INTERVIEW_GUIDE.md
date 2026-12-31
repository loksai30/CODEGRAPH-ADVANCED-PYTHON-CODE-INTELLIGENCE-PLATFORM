# CodeGraph engineering interview guide

Questions and answers describe the current implementation rather than planned
features.

1. **Why parse AST instead of importing source?** `codegraph/analysis.py`
   parses with `ast.parse`; imports could execute arbitrary module-level code.
2. **How do syntax errors affect repository scans?** `parse_file` returns a
   file-scoped warning, and `pipeline.analyze_path` continues with other files.
3. **How are symbol IDs formed?** `stable_id` hashes relative path, qualified
   name, kind and same-scope declaration ordinal.
4. **Why is line number not part of symbol identity?** Moving a definition
   should not change its ID; source lines remain edge evidence.
5. **How are duplicate function definitions represented?** They get distinct
   ordinals/IDs; a name-based call is unresolved if it matches multiple targets.
6. **What does a CALLS edge mean?** Caller -> callee; `Edge` in
   `codegraph/models.py` stores type, file, line, confidence and explanation.
7. **How does impact analysis work?** `impact_report` calls graph traversal
   backwards over `CALLS` edges from the selected target.
8. **What is the depth convention?** The changed function is depth zero; callers
   returned by a depth-N traversal are at most N call edges away.
9. **How are cycles detected?** `CodeGraph.strongly_connected_components` uses
   Tarjan's indices, low links and stack.
10. **Why filter graph traversals by relationship type?** Imports and calls have
    different meaning; the `edge_types` argument prevents mixing them.
11. **How is a shortest call path found?** `CodeGraph.shortest_path` uses BFS
    over outgoing edges and records predecessor IDs.
12. **How is recursion handled?** Traversal marks visited symbols; Tarjan uses
    an explicit on-stack set.
13. **How does call resolution handle aliases?** `pipeline.analyze_path`
    resolves a local import-binding map before same-module names.
14. **How does it distinguish external imports?** It resolves only names in
    the scanned repository module index; absent targets get warnings.
15. **Why not call `importlib` to resolve modules?** Installed packages might
    shadow repository modules and importing executes analyzed code.
16. **What method dispatch is supported?** Clear `self`/`cls` methods,
    inherited methods and simple locally assigned class instances.
17. **What does it do with dynamic attribute calls?** Emits an
    `UNRESOLVED_CALL` warning instead of guessing.
18. **How are import cycles scoped?** The UI and CLI run SCC detection over
    `IMPORTS` edges only.
19. **What keeps graph edges valid?** `CodeGraph.__post_init__` checks that both
    endpoint IDs exist.
20. **How are duplicate edges prevented?** The graph deduplicates source,
    target, type and file; SQLite preserves line-specific evidence rows.
21. **What is a snapshot?** One completed `analysis_snapshots` row plus its
    files, symbols, edges, warnings and metrics in SQLite.
22. **How is snapshot persistence atomic?** `save_analysis` inserts the snapshot
    and related rows inside a SQLite transaction.
23. **How are repositories deleted?** `delete_repository` relies on declared
    foreign-key cascades from repositories to snapshots and child records.
24. **What is persisted for incremental indexing?** Current runs save SHA-256
    hashes; they do not yet skip parsing unchanged files.
25. **How does archive safety work?** `extract_zip` validates names, file types,
    member count and expansion sizes, then writes files individually.
26. **Can source execute during GitHub import?** No. `github_importer` fetches
    metadata and source archive bytes; the AST parser reads source only.
27. **How are GitHub redirect hosts restricted?** `_SafeRedirect` permits only
    HTTPS redirects to the GitHub API and archive hosts.
28. **Why limit graph visualization?** `app._graph_figure` selects a focused
    neighborhood and caps display nodes instead of rendering a huge graph.
29. **How does the app avoid a reanalysis for search?** Analysis is an explicit
    action; UI search reads the saved snapshot ID from session state.
30. **What drives dashboard counts?** The UI builds `CodeGraph` from persisted
    `Analysis` records and calls `statistics`.
31. **How are database queries protected from injection?** `storage.py` uses
    bound parameters for values; the schema is static SQL.
32. **What do test recommendations claim?** `test_recommendations` returns
    candidates with evidence and reasons, not guaranteed complete coverage.
33. **What does "potentially unused" mean?** `unused_candidates` finds callable
    symbols without known incoming call/reference/test edges and labels them
    for manual review.
34. **How are repository root paths treated?** `scan_python_files` resolves
    the root, skips links and caps directory depth, file count and bytes.
35. **Why use SQLite rather than a graph database?** The product is local and
    single-user; SQLite provides durable transactions without extra services.
36. **What is an important remaining analysis risk?** Python's dynamic runtime
    binding can create edges the supported static syntax cannot see; unresolved
    warnings and `docs/LIMITATIONS.md` communicate that boundary.
