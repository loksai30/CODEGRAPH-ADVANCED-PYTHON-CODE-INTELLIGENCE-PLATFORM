# CodeGraph

**Understand your code before changing it.**

CodeGraph is a local Python codebase explorer and change-impact analyzer. It
parses Python source without importing or executing it, builds a directed graph
with file/line evidence, and answers: **if I change this function, which known
callers may be affected?**

> **Scope:** this initial implementation is a working static-analysis
> foundation, not a complete whole-program Python analyzer. Supported behavior
> and known limitations are explicit in [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Features

- Parse local Python repositories, safe ZIP uploads, and public GitHub repository
  archives (with metadata and default-branch discovery).
- Extract modules, functions, async functions, nested functions, classes and
  methods with stable IDs, signatures, source locations and docstrings.
- Resolve repository-local imports and uniquely identifiable local/imported
  function calls, import aliases, module aliases, class inheritance and simple
  `self.method()` calls.
- Build directed `CONTAINS`, `IMPORTS`, `CALLS`, `INHERITS` and evidence-backed
  `TESTS` relationships.
- Explore incoming impact and outgoing call dependencies with depth-limited
  BFS, find shortest call paths, detect import SCCs with Tarjan's algorithm and
  view deterministic graph statistics.
- Detect structural snapshot differences, suggest directly related tests and
  list potentially unused functions for manual review.
- Show lightweight function/module line, branch, nesting and approximate
  cyclomatic metrics.
- Persist repositories and immutable analysis snapshots in SQLite.
- Export JSON, CSV and Markdown architecture/dependency reports.
- Use the searchable Streamlit explorer, focused Plotly graph and impact /
  architecture views.
- Inspect the bundled authentication, inheritance and circular-import demo.

## Requirements and installation

Python 3.11 or newer is required. The analyzer uses the Python standard library;
Streamlit and Plotly power the UI.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt
```

Dependencies are pinned in `requirements.txt` and `requirements-dev.txt`.

## Run the application

For a step-by-step local, CLI, testing, and Docker guide, see
[RUNBOOK.md](RUNBOOK.md).

```bash
streamlit run app.py
```

In the sidebar, analyze a local directory, upload a ZIP archive, or paste a
public GitHub repository URL. Select a saved repository and open its latest
snapshot on subsequent runs. The application stores its SQLite database at
`~/.local/share/codegraph/codegraph.sqlite3` by default; set `CODEGRAPH_DB` to
choose another location.

Try the demo from the repository root:

```bash
python -m codegraph analyze examples/demo_repository
python -m codegraph impact examples/demo_repository auth.token.verify_token --depth 2
python -m codegraph cycles examples/demo_repository
python -m codegraph export examples/demo_repository --format markdown
```

The demo's depth-two callers of `auth.token.verify_token` include
`auth.session.login_user`, `auth.session.refresh_session`, and
`app.controller.handle_login`; the unrelated controller function is not part
of that impact.

## CLI

```bash
python -m codegraph --help
python -m codegraph analyze ./project [--database PATH]
python -m codegraph impact ./project package.module.symbol --depth 2
python -m codegraph graph ./project
python -m codegraph cycles ./project
python -m codegraph export ./project --format json --kind architecture
python -m codegraph compare SNAPSHOT_ID_1 SNAPSHOT_ID_2
```

`analyze` stores a new successful snapshot and prints its ID. Impact, graph,
cycle, and export commands run the same analysis pipeline and persist their
snapshot; impact runs also save their generated impact report. Export accepts
`--kind architecture` or `--kind dependencies`. `compare` compares snapshots in
the selected database. Symbol selection must be unique; use a qualified name
when names collide.

## How analysis works

```mermaid
flowchart LR
    Input[Directory / ZIP / GitHub archive] --> Scan[Bounded Python file scan]
    Scan --> AST[Per-file Python AST parse]
    AST --> Resolve[Repository-local conservative resolution]
    Resolve --> Graph[Evidence-bearing directed graph]
    Graph --> SQLite[(Immutable SQLite snapshot)]
    SQLite --> CLI[CLI and report exports]
    SQLite --> UI[Streamlit + focused Plotly view]
```

Source is parsed with `ast.parse`; imports and function bodies are never
executed. Module imports and symbol calls are separate relationships. `CALLS`
edges point from caller to callee. Impact analysis walks those edges backwards;
callee exploration walks them forwards. `IMPORTS` edges point from importing
module to imported module. Each resolved edge includes its evidence path and
source line.

Call resolution is intentionally conservative: direct same-module names,
imported names and aliases, module aliases, clear `self` methods, inherited
methods, and straightforward locally constructed instances are supported.
Unresolved or ambiguous cases are warnings, not guessed edges. See
[Architecture](docs/ARCHITECTURE.md) and [Limitations](docs/LIMITATIONS.md).

## Persistence, safety, and reports

SQLite stores repository metadata, files and hashes, per-run snapshots, symbols,
relationships, warnings, metrics and impact reports. Source previews verify
their file hash against the selected snapshot and are suppressed if the local
file has since changed. Foreign keys and a transaction protect each snapshot.
A failed parse is isolated to its file.
Comparisons are structural; a changed source location is evidence, not proof of
a semantic change or rename.

ZIP ingestion rejects traversal, symbolic links, unsupported file types,
oversized archives and too many members. Local scans skip links and cap
directory depth, file count, source-file size and total read size. GitHub
intake accepts only public `https://github.com/{owner}/{repo}` URLs, uses
finite timeouts, validates redirects and limits downloads. Imported code is
never run or installed.

Reports are available as JSON, CSV and Markdown:

```bash
python -m codegraph export ./project --format json > architecture.json
python -m codegraph export ./project --format csv --kind dependencies > dependencies.csv
python -m codegraph export ./project --format markdown > report.md
```

## Tests and quality checks

```bash
pytest
ruff check codegraph app.py tests
mypy codegraph
```

The tests cover parser error isolation, alias and method resolution, impact
depth and direction, import cycles, database round-trips, archive safety and
report output. Measured validation results belong in
[docs/EVALUATION.md](docs/EVALUATION.md); no unexecuted coverage or performance
claim is made.

## Docker

```bash
docker compose up --build
```

Open `http://localhost:8501`. Compose mounts a named `codegraph-data` volume so
the local SQLite database survives container recreation. Do not expose this
single-user development application to untrusted networks without adding
authentication and deployment-specific controls.

## Reference research and attribution

Design research covered Pyan3, PyCG, Grimp, pydeps, GitNexus, CodeGraph by
FalkorDB, and Sourcetrail. CodeGraph is implemented independently and does not
copy their source. See [docs/REFERENCE_RESEARCH.md](docs/REFERENCE_RESEARCH.md)
for links, selected ideas and license metadata caveats.

## Development status

The current release focuses on local static analysis, a single-user UI,
safe repository intake, graph queries and persisted snapshots. Incremental
cross-file cache reuse, complete Python binding semantics, broad automated
test discovery, rich snapshot semantics and deployment at scale remain future
work. See [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) and
[docs/TECHNICAL_RISKS.md](docs/TECHNICAL_RISKS.md).
