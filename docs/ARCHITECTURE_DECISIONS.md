# Architecture decisions

## Python AST and standard-library graph algorithms

Use `ast` and standard-library data structures rather than executing imports or
adding a graph framework. This keeps analysis reproducible and limits the
trusted computing base. Consequence: dynamic Python behavior cannot be resolved
with certainty.

## Directed, evidence-bearing edges

Every relationship has a source, target, type and source location. Calls point
from caller to callee; imports point from importer to imported module. Reverse
indexes support impact queries without changing stored meaning. Ambiguity is a
warning/unresolved record, not a guessed edge.

Repeated callsites between the same endpoints remain distinct edge evidence
rows when their source lines differ. Snapshot comparison uses a canonical key
that excludes source line numbers.
Every traversal specifies relationship types; impact uses reverse `CALLS`,
callee exploration uses forward `CALLS`, and import-cycle analysis uses
`IMPORTS`.

## Immutable analysis snapshots

Each successful run is a new snapshot. Content hashes identify unchanged
inputs, but cross-file relationships are reconciled for each snapshot to avoid
stale edges. Deleted files are absent from the next snapshot, along with their
symbols and evidence; references to those symbols are re-resolved as unresolved.
SQLite transactions make snapshot insertion atomic.

IDs combine repository-relative file path, lexical qualified name, symbol
kind, and declaration ordinal within a scope. This distinguishes repeated
definitions without relying on line number. Name resolution refuses ambiguous
same-scope duplicate bindings.

The scanner treats explicit root and `src/` as distinct import roots. Duplicate
module names across roots are ambiguous rather than silently shadowed.
Unsupported namespace-package semantics are left unresolved.

## SQLite

SQLite provides local persistence, transactions and foreign-key enforcement
without a server. Data is namespaced by repository and snapshot. JSON metadata
keeps AST-specific fields extensible while core identity/location columns
remain queryable.

## Streamlit and Plotly as optional UI layer

Keep the analyzer, CLI and storage usable without importing the UI dependency.
Plotly is for focused graph views; symbol search and tables remain the fallback
for large graphs.

## Conservative import resolver

Only repository-local modules are resolved. Python's environment-dependent
import machinery is intentionally not used, so an installed package cannot
accidentally be mistaken for an analyzed source file.
