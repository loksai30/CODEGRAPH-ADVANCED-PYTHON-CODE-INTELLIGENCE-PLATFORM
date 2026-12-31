# Evaluation

## Environment and final checks

Validation ran on Linux with Python 3.12.3.

| Check | Result |
|---|---|
| Ruff lint and format | Passed |
| mypy (`codegraph`) | Passed |
| Pytest and Streamlit AppTest | 38 passed |
| Overall pytest-cov | 82% |
| AST analysis module coverage | 92% |
| Graph module coverage | 95% |
| Pipeline module coverage | 84% |
| SQLite storage module coverage | 96% |
| Runtime/development dependency locks | Resolver outputs match pinned package/version sets |
| Docker image build | Passed with the pinned runtime dependency set |
| Container health and persistence | Health endpoint returned `ok`; demo analysis persisted through container restart on the mounted SQLite volume |

Coverage is aggregate across `codegraph`; command-line entry-point lines that
are exercised through subprocess tests are not attributed to the parent
pytest process. The test suite checks archive/path safety, parser behavior,
resolution evidence, graph algorithms, SQLite transactions and snapshots,
CLI behavior, and Streamlit workflows. Coverage is a measure of exercised
lines, not proof of completeness.

## Review rounds

- The independent pre-coding plan review corrected contracts for duplicate
  symbols, canonical edge evidence, deleted-file reconciliation, graph filters,
  import-root ambiguity, and scan limits before implementation.
- The first implementation review led to fixes for lexical call resolution,
  retained callsite evidence, ZIP handling, and SQLite referential integrity.
- The integration review led to hash-verified source previews for old
  snapshots, commit-SHA-pinned GitHub archives, GitHub commit retention on
  re-analysis, surfaced SQLite errors, persisted impact reports, and a
  reachable CLI dependency-report option. Regression tests cover the
  corrected behaviors.

## Repository self-analysis

The final analyzer scanned 29 Python files in this repository and produced
162 nodes and 486 stored graph edges: 203 calls, 39 imports, one import-cycle
group, and 1,086 warnings. The warning count reflects the analyzer's
conservative, incomplete model when analyzing a full application and its
tests; this is a smoke-test observation, not a claim that every warning is
actionable or every relationship is resolved.

## Synthetic performance sample

The following local microbenchmark used generated Python projects with ten
functions per file and a linear call/import chain. Each analysis time is the
median of three runs; BFS and SCC are medians of ten runs. Times are not
performance guarantees and do not represent large or diverse production
repositories.

| Python files | Symbols | Edges | Analysis (ms) | Depth-4 BFS (ms) | Import SCC (ms) |
|---:|---:|---:|---:|---:|---:|
| 10 | 111 | 218 | 9.381 | 0.0032 | 0.1350 |
| 30 | 331 | 658 | 30.172 | 0.0034 | 0.4161 |
| 60 | 661 | 1,318 | 58.794 | 0.0046 | 0.8578 |

## Security and scope

Automated tests exercise ZIP traversal and symlink rejection plus GitHub URL
validation. The importer also enforces redirect-host, timeout, and response
size limits; end-to-end network behavior was not tested. Repository source is
parsed but never executed or installed. Provider-backed secret scanning and
CodeQL checks were not available in this environment; their status is **not
run**.

This is a functional first implementation, not full parity with every
capability in the master specification. In particular, rescans currently
reparse selected files rather than reusing an incremental cache; dynamic
Python binding, reflection, complex callbacks, namespace-package semantics,
configured architecture-layer rules, broad snapshot comparison workflows,
and comprehensive test-coverage inference remain unsupported or partial.
See [Limitations](LIMITATIONS.md) for the behavior boundaries.
