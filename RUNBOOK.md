# CodeGraph Runbook

This runbook covers local setup, launching the interface, using the command
line, running checks, and starting the optional Docker deployment. Run commands
from the repository root unless a step says otherwise.

## 1. Check prerequisites

- Python 3.11 or newer
- Git, if you need to clone the repository
- Docker Compose, only for the Docker option

Check the Python version:

```bash
python --version
```

## 2. Create an environment and install dependencies

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Linux or macOS:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the pinned runtime and development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

## 3. Start the Streamlit application

Optionally choose a database location before starting the application.
CodeGraph creates the parent directory when it initializes the database.

Linux or macOS:

```bash
export CODEGRAPH_DB="$PWD/.codegraph/codegraph.sqlite3"
streamlit run app.py
```

Windows PowerShell:

```powershell
$env:CODEGRAPH_DB = "$PWD\.codegraph\codegraph.sqlite3"
streamlit run app.py
```

Open the local URL printed by Streamlit, normally
`http://localhost:8501`. Use the sidebar to load the bundled demo, analyze a
local directory, upload a ZIP archive, or import a public GitHub repository.
Use **Open latest snapshot** to return to a saved analysis. Press `Ctrl+C` in
the terminal to stop the application.

If `CODEGRAPH_DB` is not set, the database defaults to
`~/.local/share/codegraph/codegraph.sqlite3` on Linux and macOS (or the
equivalent home-directory path on other platforms).

## 4. Try the command-line interface

`python -m codegraph` runs the CLI without installing the project as a package.
These example commands use one database for the demo:

```bash
python -m codegraph analyze examples/demo_repository \
  --database .codegraph/demo.sqlite3
python -m codegraph impact examples/demo_repository auth.token.verify_token \
  --depth 2 --database .codegraph/demo.sqlite3
python -m codegraph cycles examples/demo_repository \
  --database .codegraph/demo.sqlite3
python -m codegraph export examples/demo_repository --format markdown \
  --database .codegraph/demo.sqlite3
```

To see all options:

```bash
python -m codegraph --help
python -m codegraph export --help
```

The `impact`, `cycles`, and `export` commands analyze the supplied directory
and save a new snapshot, just as `analyze` does. `compare` instead reads two
existing snapshot IDs:

```bash
python -m codegraph compare FIRST_SNAPSHOT_ID SECOND_SNAPSHOT_ID \
  --database .codegraph/demo.sqlite3
```

## 5. Run the tests and quality checks

Run these commands from the repository root with the development environment
active:

```bash
pytest
ruff check codegraph app.py tests
mypy codegraph
```

The test command includes the configured coverage report. To run one test
module while debugging:

```bash
pytest -q tests/unit/test_pipeline.py
```

## 6. Run with Docker (optional)

With Docker available:

```bash
docker compose up --build
```

Open `http://localhost:8501`. Compose persists the SQLite database in the
`codegraph-data` named volume. Stop the service with `Ctrl+C`; remove the
container with `docker compose down`. The named volume is retained unless
explicitly removed.

## Troubleshooting

- **`ModuleNotFoundError` or missing Streamlit/Ruff/pytest:** activate the
  virtual environment and repeat the dependency installation step.
- **Database path or permission errors:** set `CODEGRAPH_DB` to a writable
  path. Ensure the parent directory can be created by your user.
- **No symbols appear:** confirm the selected directory contains `.py` files.
  Scan limits and parse errors are listed in the analysis warnings.
- **GitHub import fails:** check network access and provide a public
  `https://github.com/{owner}/{repository}` URL. Imported source is parsed but
  not executed or installed.
- **Docker cannot start:** verify the Docker daemon is running before invoking
  Compose.
