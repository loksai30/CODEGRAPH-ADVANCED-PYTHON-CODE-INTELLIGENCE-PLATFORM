# Architecture

```mermaid
flowchart TD
    Local[Local directory] --> Scan[Safe file scanner]
    ZIP[ZIP upload] --> Validate[Archive validator]
    GitHub[Public GitHub URL] --> Fetch[GitHub metadata/archive fetch]
    Validate --> Scan
    Fetch --> Scan
    Scan --> Parse[AST extraction]
    Parse --> Resolve[Repository-local import and call resolution]
    Resolve --> Graph[Directed evidence graph]
    Graph --> SQLite[(SQLite snapshots)]
    SQLite --> CLI[CLI and JSON/CSV/Markdown exports]
    SQLite --> UI[Streamlit + Plotly explorer]
```

## Data flow and boundaries

Ingestion yields bounded source paths and immutable file content hashes. Local
scans skip symlinks, cap nesting at 32 directories and files at 5,000, reject
individual source files over 2 MiB, and cap total read bytes at 100 MiB. Each
file is parsed independently; syntax errors become warnings and do not prevent
other modules from being analyzed. Extracted records are pure Python data
objects. A repository-local module index resolves imports, and lexical symbol
maps resolve only supported call forms. Relationship direction is documented in
`IMPLEMENTATION_PLAN.md`. Resolution evidence includes source path and line.

Graph algorithms are independent of persistence and UI. The pipeline builds a
complete snapshot in memory and inserts it transactionally. A prior successful
snapshot remains available if a new scan fails. Snapshot identity is separate
from repository identity.

SQLite is the durable source of truth. The UI stores selected repository and
snapshot identifiers in Streamlit session state; read-only widgets do not rerun
analysis. The CLI and UI call the same analysis and storage interfaces.

## Trust boundaries

Imported archives and network sources are untrusted. ZIP paths are checked
before extraction; links and non-regular files are rejected; entry counts and
uncompressed sizes are bounded. GitHub URLs are constrained to github.com and
downloads have finite timeouts and size limits. Analyzed Python is parsed but
never imported, executed, installed or tested.

## First implementation scope

Static imports and direct, uniquely identifiable calls are supported. Dynamic
imports, reflection, complex aliases, dependency injection, general
polymorphism and runtime behavior are not inferred. The UI graph is scoped to
selected symbols and remains searchable independently of visualization.
