# CODEGRAPH – ADVANCED PYTHON CODE INTELLIGENCE PLATFORM
## MASTER PROMPT FOR COMPLETE SOFTWARE DEVELOPMENT FROM SCRATCH

You are a Principal Python Engineer, Software Architect, Static Analysis Specialist, Graph Algorithm Engineer, Database Engineer and Quality Assurance Engineer.

Your responsibility is to build a complete, advanced and professionally structured software product named:

**CodeGraph – Python Codebase Explorer and Change Impact Analyzer**

You must work directly inside the currently opened GitHub repository.

You are responsible for the entire software development lifecycle:

1. Repository inspection.
2. Existing-product research.
3. Architecture design.
4. Plan validation.
5. Project initialization.
6. Module implementation.
7. Graph algorithm implementation.
8. User interface development.
9. Database integration.
10. Automated testing.
11. Application execution.
12. Performance measurement.
13. Security validation.
14. Code review.
15. Documentation.
16. Final deployment verification.

Actually create and modify the project files. Do not return only code snippets, suggestions or architecture diagrams.

The result must be a genuinely functional software product, not a static UI prototype.

The project should contain technically meaningful engineering work while keeping every major design decision understandable and defensible in SDE interviews.

Build from scratch. Use existing software projects as research references, but implement CodeGraph independently.

---

# PART 1 – PRODUCT VISION

## Product identity

Name: CodeGraph

Full name: Python Codebase Explorer and Change Impact Analyzer.

Tagline: Understand your code before changing it.

Product category: Developer productivity, code intelligence, static analysis and software architecture.

## Problem

Developers working with unfamiliar repositories often struggle to understand:

- Which functions call other functions.
- Which modules depend on other modules.
- How classes and methods are connected.
- Which code components are affected by modifying a particular function.
- Whether a repository has circular dependencies.
- Which tests should be considered after a change.
- Which modules are highly coupled.
- How dependencies change between repository versions.

These investigations are often manual and time-consuming.

## Product solution

Build CodeGraph, a Python-based code intelligence platform that analyzes Python repositories and transforms their source-code structures into an interactive dependency graph.

Developers should be able to understand the architecture of a repository, explore functions and classes, identify dependency paths and perform change-impact analysis.

The core product question is:

**If I change this function, which other components of the application may be affected, and why?**

CodeGraph must support evidence-backed answers using actual source files, symbol locations and dependency paths.

## Main user workflow

1. Import a public Python GitHub repository or ZIP archive.
2. Analyze its Python source files.
3. Extract modules, functions, classes and methods.
4. Resolve supported imports and function calls.
5. Build a directed code dependency graph.
6. Explore the repository visually.
7. Search for specific symbols.
8. Inspect their dependencies.
9. Perform change-impact analysis.
10. Identify circular dependencies and architectural hotspots.
11. Obtain test recommendations.
12. Compare different repository snapshots.
13. Export analysis reports.

Keep all capabilities within one Python application.

---

# PART 2 – EXISTING PROJECT RESEARCH

Study these existing projects to understand algorithms, architecture and product features.

They are references, not implementation dependencies.

## 1. Pyan3

https://github.com/Technologicat/pyan

Study:
- Python call graph generation.
- Function and method relationships.
- Module dependencies.
- Call paths.
- Cycle handling.
- Dependency visualization.

## 2. PyCG

https://github.com/vitsalis/PyCG

Study:
- Static Python call graph generation.
- Import analysis.
- Function binding.
- Scope analysis.
- Higher-order functions.
- Class hierarchy.
- Static resolution limitations.

## 3. Grimp

https://github.com/python-grimp/grimp

Study:
- Module dependency graphs.
- Direct and indirect imports.
- Circular imports.
- Upstream and downstream dependency queries.

## 4. pydeps

https://github.com/davidfstr/pydeps

Study:
- Module dependency visualization.
- Import graph construction.
- Coupling visualization.
- Dependency filtering.

## 5. GitNexus

https://github.com/nxpatterns/gitnexus

Study:
- Codebase indexing.
- Symbol relationships.
- Dependency exploration.
- Impact analysis.
- Context retrieval.
- Change detection.

Do not copy its Node.js architecture.

## 6. CodeGraph by FalkorDB

https://github.com/codegraph-ai/CodeGraph

Study:
- Modern graph-based code intelligence.
- Symbol search.
- Dependency tracing.
- Developer-oriented navigation.
- Code intelligence workflows.

Do not copy its implementation or infrastructure.

## 7. Sourcetrail

https://github.com/CoatiSoftware/Sourcetrail

Study:
- Interactive source-code navigation.
- Symbol exploration.
- Graph interface.
- Cross-reference visualization.

Use it as a historical design reference.

## Research instructions

Before implementation:

- Understand the feature sets of these tools.
- Identify which features are relevant to CodeGraph.
- Compare their approaches.
- Record important design lessons.
- Identify features CodeGraph can implement independently.
- Identify limitations in a Python AST-based implementation.
- Avoid adding technologies merely because another project uses them.

Create:

`docs/REFERENCE_RESEARCH.md`

Include:
- Project name.
- Repository URL.
- Main capabilities.
- Useful design ideas.
- Relevant implementation lessons.
- Features selected for CodeGraph.
- Features deliberately excluded.
- License and attribution considerations.

Do not copy substantial code from other projects.

---

# PART 3 – DEVELOPMENT PLAN AND VALIDATION BEFORE CODING

Do not immediately generate application files.

First inspect the current repository and development environment.

## Stage 1: Environment inspection

Identify:

- Current Git branch.
- Remote repository configuration.
- Actual default remote branch.
- Python version.
- Available disk space.
- Available execution environment.
- Existing project files.
- Existing dependencies.
- Whether the repository is empty.

Do not assume that the default Git branch is named `main`.

Inspect the remote HEAD and available branches before using a branch name.

If the repository is empty, determine the correct initialization process. Do not repeatedly attempt to clone a nonexistent branch.

If the Copilot environment cannot be initialized because of an environment lifecycle error, stop redundant retries and report the blocker rather than creating fake files or claiming completion.

## Stage 2: Architecture design

Create:

- `docs/IMPLEMENTATION_PLAN.md`
- `docs/ARCHITECTURE.md`
- `docs/ARCHITECTURE_DECISIONS.md`
- `docs/TECHNICAL_RISKS.md`
- `docs/REFERENCE_RESEARCH.md`

Create a feature-to-module mapping.

Every feature must have:
- Defined purpose.
- Required inputs.
- Expected outputs.
- Implementation module.
- Database requirements.
- Tests.
- Acceptance criteria.

## Stage 3: Independent plan validation

Before coding, conduct a separate review of the proposed architecture.

Verify:

1. All graph relationships have unambiguous directions.
2. Symbol IDs are stable and unique.
3. Import resolution supports the documented patterns.
4. Function resolution is conservative and scope-aware.
5. Graph algorithms have clear input and output contracts.
6. Incremental analysis cannot leave stale graph relationships.
7. Snapshot comparison is supported by the data model.
8. The database is sufficient for all required capabilities.
9. Streamlit state management is properly designed.
10. All external repository input is treated as untrusted.
11. All major features can be deterministically tested.
12. The technology stack is compatible.
13. The project is not unnecessarily complicated.
14. All features are realistically implementable.
15. Documentation requirements match the planned implementation.

Correct every contradiction before implementation.

Write the validation outcome into the implementation plan.

Proceed without asking unnecessary confirmation for routine engineering decisions.

---

# PART 4 – FINAL TECHNOLOGY STACK

Use:

| Area | Technology |
|---|---|
| Language | Python 3.11+ |
| UI | Streamlit |
| Code parsing | Python built-in AST |
| Scope information | Python symtable where useful |
| Graph structures | Python dataclasses and adjacency lists |
| Algorithms | BFS, DFS, Tarjan SCC |
| Visualization | Plotly |
| Database | SQLite |
| Unit testing | Pytest |
| UI testing | Streamlit AppTest |
| Linting | Ruff |
| Type checking | mypy |
| Coverage | pytest-cov |
| Containerization | Docker |
| Local CLI | argparse |
| CI/CD | GitHub Actions |

Use Python as the application implementation language.

The source code being analyzed must be Python.

Do not use:
- React.
- JavaScript application code.
- TypeScript application code.
- Node.js.
- Express.
- FastAPI.
- Flask.
- Tree-sitter.
- NetworkX.
- Neo4j.
- Vector databases.
- External LLM APIs.

Do not build separate microservices.

Use the Python standard library whenever it is sufficient.

Check package compatibility and official documentation.

Pin all dependencies.

Provide reproducible development and deployment environments.

---

# PART 5 – REPOSITORY INGESTION

Support:

1. Public GitHub repositories.
2. User-uploaded ZIP repositories.
3. Bundled demo repositories.
4. Existing locally imported repositories.

## GitHub import

Use GitHub's public repository API and source archives.

Retrieve:
- Owner.
- Repository name.
- Description.
- Default branch.
- Commit SHA.
- Repository metadata.

Do not assume the branch is named `main`.

Use safe URL validation and restrict network hosts.

Implement:
- Network timeouts.
- Download limits.
- Rate-limit handling.
- Error handling.
- Indexing status.
- Temporary storage.
- Safe cleanup.

## ZIP import

Validate:
- Absolute paths.
- Path traversal.
- Symbolic links.
- File types.
- File sizes.
- Archive sizes.
- Number of extracted files.

Never execute repository source files.

Never install repository dependencies.

Never execute package scripts or repository build commands.

Use a controlled application data directory.

## Repository management

Allow:
- Repository import.
- Repository selection.
- Repository deletion.
- Re-analysis.
- Snapshot access.
- Repository metadata viewing.
- Scan history.

---

# PART 6 – AST ANALYSIS ENGINE

Build a complete but conservative Python static-analysis engine.

Use:

- `ast.parse`
- `ast.NodeVisitor`
- `ast.walk`
- `ast.FunctionDef`
- `ast.AsyncFunctionDef`
- `ast.ClassDef`
- `ast.Call`
- `ast.Name`
- `ast.Attribute`
- `ast.Import`
- `ast.ImportFrom`
- `ast.Assign`
- `ast.AnnAssign`
- `ast.Return`
- `ast.Try`
- `ast.If`
- `ast.For`
- `ast.While`
- `ast.With`
- `ast.comprehension`

Use `symtable` to supplement AST scope analysis when useful.

## Extract entities

- REPOSITORY.
- MODULE.
- FUNCTION.
- ASYNC_FUNCTION.
- NESTED_FUNCTION.
- CLASS.
- METHOD.
- PROPERTY.
- TEST.

For every entity record:
- Stable ID.
- Name.
- Qualified name.
- Symbol type.
- Module path.
- Relative file path.
- Start and end line.
- Parent scope.
- Parameters.
- Return annotations.
- Type annotations.
- Decorators.
- Docstring where present.

Support:
- Nested functions.
- Class methods.
- Static methods.
- Class methods.
- Properties.
- Decorated functions.
- Async functions.
- Function annotations.
- Multiple definitions with identical names.

Do not execute imported code to identify symbols.

Handle SyntaxError separately for each file.

Record unsupported syntax and extraction warnings.

---

# PART 7 – ADVANCED IMPORT RESOLUTION

Implement module discovery and a dedicated import resolver.

Support:

- Absolute imports.
- Relative imports.
- Aliased imports.
- Package imports.
- `__init__.py`.
- `src/` layouts.
- Internal module imports.
- Imports from internal modules.
- Imported functions and classes.
- Module aliases.
- Re-export patterns when safely identifiable.

Classify imports as:

- Internal.
- Standard library.
- Third-party.
- Unresolved.
- Ambiguous.

Do not accidentally resolve an external import to an unrelated locally installed Python module.

Do not import or execute analyzed source modules.

Document unsupported wildcard and dynamic imports.

Create source-line evidence for import relationships.

---

# PART 8 – SCOPE-AWARE FUNCTION-CALL RESOLUTION

This is one of the most important implementation modules.

Implement conservative static call resolution in separate stages.

### Same-module calls

```python
def validate():
    return True

def login():
    return validate()
```

Expected:

login → validate

### Imported functions

```python
from auth import verify_token

def login():
    return verify_token()
```

### Aliased functions

```python
from auth import verify_token as check_token

def login():
    return check_token()
```

### Module-qualified functions

```python
import auth as auth_module

def login():
    return auth_module.verify_token()
```

### Class methods

```python
class Auth:
    def validate(self):
        return True

    def login(self):
        return self.validate()
```

### Instance and class methods

Support simple identifiable object construction and calls when the class type is unambiguous.

### Inheritance

Extract:
- Child-parent class relationships.
- Methods overriding parent methods.
- Supported `super()` calls.

Resolve inherited calls only where the target is clear.

### Function references

Support basic function aliasing and assigned references when statically identifiable.

## Confidence and evidence

Each relationship should record:

- Resolution type.
- Confidence category.
- Source file.
- Source line.
- Resolution explanation.

Use:
- HIGH.
- MEDIUM.
- UNRESOLVED.

Do not create unsupported numerical confidence scores.

Never fabricate relationships for dynamic dispatch, reflection, monkey patching, complex callbacks or unresolved dependency injection.

The application must display unresolved analysis cases.

---

# PART 9 – GRAPH CONSTRUCTION

Use custom directed graph data structures.

Do not use NetworkX.

Create dataclasses for nodes and edges.

## Node types

- REPOSITORY.
- MODULE.
- FUNCTION.
- ASYNC_FUNCTION.
- NESTED_FUNCTION.
- CLASS.
- METHOD.
- PROPERTY.
- TEST.

## Relationship types

CONTAINS:
- Repository → Module.
- Module → Function.
- Module → Class.
- Class → Method.
- Function → Nested Function.

IMPORTS:
- Module → Module.

CALLS:
- Caller → Callee.

INHERITS:
- Child Class → Parent Class.

DECORATED_BY:
- Function or Method → Decorator.

TESTS:
- Test → Tested Symbol, only when supported by evidence.

REFERENCES:
- Symbol → Referenced symbol, only for clearly identifiable supported references.

Use relationship types conservatively.

Maintain:
- Forward adjacency.
- Reverse adjacency.
- Import adjacency.
- Inheritance adjacency.
- Symbol index.
- Qualified-name index.

Implement:
- Duplicate-node detection.
- Duplicate-edge prevention.
- Endpoint validation.
- Stable ID generation.
- Graph serialization.
- Graph reconstruction from SQLite.

---

# PART 10 – GRAPH ALGORITHMS

Implement algorithms independently in Python.

## A. BFS impact analysis

Start with a selected function.

Traverse incoming CALLS relationships.

Return:
- Direct callers.
- Indirect callers.
- Affected files.
- Dependency paths.
- Shortest discovered paths.
- Depth.
- Confidence.
- Source evidence.

Support depth controls.

Prevent revisiting nodes.

Handle cyclic graphs safely.

Use `collections.deque`.

Complexity:

O(V + E)

## B. DFS dependency exploration

Traverse outgoing calls to understand what a function uses.

Provide configurable depth and cycle protection.

## C. Shortest dependency path

Use BFS to connect two selected symbols through graph relationships.

Show the complete path and source references.

## D. Tarjan SCC

Implement Tarjan's Strongly Connected Components algorithm.

Detect:
- Circular imports.
- Cyclic module dependencies.
- Mutually recursive function groups where meaningful.

Return each cycle group and evidence.

## E. Fan-in and fan-out

Calculate:
- Function fan-in.
- Function fan-out.
- Module fan-in.
- Module fan-out.
- Class dependency counts.

## F. Graph statistics

Calculate:
- Number of nodes.
- Number of edges.
- Number of modules.
- Number of functions.
- Number of classes.
- Number of imports.
- Number of calls.
- Resolved and unresolved relationships.
- Average module dependency count.
- Connected components.
- Isolated symbols.
- Largest dependency groups.

## G. Dependency ranking

Rank affected components using transparent deterministic factors:
- Direct versus indirect dependency.
- Shortest path depth.
- Resolution category.
- Number of distinct dependency paths.

Expose the reasons for rankings.

Do not use ML-based or opaque scores.

---

# PART 11 – MODULE ARCHITECTURE INTELLIGENCE

Build a separate module-level architecture explorer.

Show:
- Import relationships.
- Upstream modules.
- Downstream modules.
- Circular dependencies.
- High fan-in modules.
- High fan-out modules.
- Highly connected modules.
- Isolated modules.
- Unresolved dependencies.

Add optional architecture-layer rules through a simple configuration file.

For example:

```yaml
layers:
  presentation:
    - "ui.*"
  services:
    - "services.*"
  data:
    - "database.*"

allowed_dependencies:
  presentation:
    - services
  services:
    - data
  data: []
```

Validate module imports against these configured rules.

Report potential dependency-boundary violations.

These results must be rule-based and explainable.

Do not automatically label all unusual dependencies as software defects.

---

# PART 12 – CODE COMPLEXITY ANALYSIS

Implement lightweight code metrics using AST.

Calculate:

- Lines of code.
- Number of functions.
- Number of classes.
- Number of methods.
- Function parameter count.
- Maximum nesting depth.
- Branch count.
- Approximate cyclomatic complexity.
- Function length.
- Module dependency count.

Document how each metric is calculated.

Provide module and function-level views.

Use metrics as developer guidance, not as definitive code-quality scores.

Do not introduce an unnecessary machine-learning quality model.

---

# PART 13 – TEST IMPACT RECOMMENDATIONS

Detect:
- Test directories.
- `test_*.py`.
- `*_test.py`.
- Test functions.
- Test classes.

Recommend tests based on:
- Imports of affected modules.
- Calls to affected functions.
- Module relationships.
- Test naming patterns.
- Existing TESTS edges.

For every recommendation display:
- Test path.
- Test function.
- Related affected symbol.
- Reason for recommendation.
- Evidence.

Label candidates as recommendations, not guaranteed complete test coverage.

Never execute imported repositories' tests automatically.

---

# PART 14 – INCREMENTAL INDEXING

Implement SHA-256-based source file hashing.

During a rescan:

1. Discover source files.
2. Calculate content hashes.
3. Identify added files.
4. Identify changed files.
5. Identify unchanged files.
6. Identify deleted files.
7. Reparse only new and changed files.
8. Reuse unchanged extraction results.
9. Remove obsolete symbols and records.
10. Re-resolve affected cross-file relationships.
11. Reconcile the dependency graph.
12. Create a new valid snapshot.

Show:
- Total files.
- Added files.
- Changed files.
- Unchanged files.
- Deleted files.
- Reparsed files.
- Reused cached records.
- Indexing duration.

Do not reuse stale edges.

Preserve the last successful snapshot if the current analysis fails.

Make changes transactional.

---

# PART 15 – SNAPSHOT AND CHANGE ANALYSIS

Allow users to maintain repository analysis snapshots.

Compare two snapshots and report:

- Added modules.
- Deleted modules.
- Modified modules.
- Added functions.
- Removed functions.
- Modified symbol signatures where identifiable.
- Added dependencies.
- Removed dependencies.
- Modified dependency paths.
- Newly detected cycles.
- Changes to architectural metrics.

Allow impact analysis on changed functions and modules.

Include evidence and limitations.

Do not claim a structural snapshot comparison is equivalent to a perfect semantic code diff.

Handle ambiguous renames conservatively.

---

# PART 16 – POTENTIALLY UNUSED SYMBOLS

Identify candidates with no known internal incoming function calls or references.

Exclude or flag:
- Entrypoint functions.
- `__main__`.
- Decorated functions.
- Public exports.
- Dynamically referenced symbols.
- Framework-specific callbacks that cannot be resolved.

Label these results:

**Potentially unused – manual review required.**

Show the evidence used to identify each candidate.

Never claim dead code has been definitively proven through static analysis alone.

---

# PART 17 – CLI INTERFACE

Implement a simple Python CLI using argparse.

Commands:

```bash
python -m codegraph analyze ./project
```

```bash
python -m codegraph impact ./project module.function --depth 2
```

```bash
python -m codegraph graph ./project
```

```bash
python -m codegraph cycles ./project
```

```bash
python -m codegraph compare snapshot1 snapshot2
```

```bash
python -m codegraph export ./project --format json
```

All CLI commands must reuse the same analysis engine as the Streamlit application.

Do not implement a second analysis pipeline.

Provide proper argument validation, help text and exit codes.

---

# PART 18 – REPORT GENERATION

Support:
- JSON.
- CSV.
- Markdown.

Generate:
- Dependency reports.
- Impact reports.
- Architecture reports.
- Circular dependency reports.
- Test recommendation reports.
- Complexity reports.
- Snapshot comparison reports.
- Indexing statistics reports.

Every report must include repository identity, snapshot information, timestamps, analyzer version and source evidence.

Do not fabricate metrics or relationships.

Provide downloadable reports in the UI.

---

# PART 19 – STREAMLIT APPLICATION

Build the complete application using Streamlit and Python.

Use Plotly for interactive dependency graphs.

Create a clean professional dark developer-oriented interface.

## Application areas

### Home
- Product introduction.
- GitHub repository import.
- ZIP import.
- Demo project.
- Repository list.

### Repository dashboard
- Real analysis statistics.
- Indexing history.
- Module counts.
- Function and class counts.
- Dependency counts.
- Warning summary.

### Code explorer
- Repository module tree.
- Searchable symbol list.
- Source preview.
- Function and class details.
- Direct callers and callees.
- Focused dependency graph.

### Impact analyzer
- Selected symbol.
- Depth control.
- Direct and indirect impacts.
- Dependency paths.
- Affected modules.
- Suggested tests.
- Export button.

### Architecture analyzer
- Module dependency graph.
- Circular dependency groups.
- Fan-in/fan-out.
- Architecture-rule violations.
- Potential hotspots.

### Complexity explorer
- Function metrics.
- Module metrics.
- Complexity filters.

### Change analysis
- Snapshot comparison.
- Added/removed symbols.
- Dependency changes.
- Change-impact report.

### Repository manager
- Re-analysis.
- Incremental indexing.
- History.
- Delete repository.

Use Streamlit session state correctly.

Do not re-run repository analysis every time a widget changes.

Persist results in SQLite.

Use focused graph views instead of rendering millions of edges simultaneously.

Use Plotly node IDs and point selection where available.

Provide a searchable symbol selector as a fallback.

All dashboard numbers must originate from actual analysis.

Provide real loading, success, error and empty states.

---

# PART 20 – DATABASE DESIGN

Use SQLite with Python sqlite3.

Create:

### repositories
- id
- name
- owner
- url
- local_path
- default_branch
- latest_commit
- created_at
- last_indexed_at
- status

### analysis_snapshots
- id
- repository_id
- commit_hash
- created_at
- analyzer_version
- python_version
- status
- statistics_json

### files
- id
- snapshot_id
- file_path
- content_hash
- parse_status

### nodes
- id
- snapshot_id
- type
- name
- qualified_name
- module_name
- file_path
- start_line
- end_line
- metadata_json

### edges
- id
- snapshot_id
- source_node_id
- target_node_id
- relationship_type
- source_file
- source_line
- confidence
- resolution_status
- evidence_json

### analysis_warnings
- id
- snapshot_id
- file_path
- line_number
- warning_type
- message

### metrics
- id
- snapshot_id
- node_id
- metric_name
- metric_value

### impact_reports
- id
- snapshot_id
- target_node_id
- depth
- report_json
- created_at

### scan_statistics
- id
- snapshot_id
- statistic_name
- statistic_value

Use:
- Foreign keys.
- Indexes.
- Parameterized SQL.
- Database transactions.
- Duplicate prevention.
- Repository isolation.
- Snapshot integrity.
- Proper deletion rules.

Database initialization must work on an empty directory.

---

# PART 21 – PROJECT STRUCTURE

Create:

```text
codegraph-advanced/
│
├── app.py
├── codegraph/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   │
│   ├── config/
│   │   ├── settings.py
│   │   └── logging_config.py
│   │
│   ├── ingestion/
│   │   ├── github_importer.py
│   │   ├── zip_importer.py
│   │   ├── archive_validator.py
│   │   └── repository_scanner.py
│   │
│   ├── analysis/
│   │   ├── ast_parser.py
│   │   ├── symbol_extractor.py
│   │   ├── scope_analyzer.py
│   │   ├── module_resolver.py
│   │   ├── import_resolver.py
│   │   ├── call_resolver.py
│   │   ├── complexity_analyzer.py
│   │   └── pipeline.py
│   │
│   ├── graph/
│   │   ├── models.py
│   │   ├── builder.py
│   │   ├── adjacency.py
│   │   ├── traversal.py
│   │   ├── impact_analyzer.py
│   │   ├── cycle_detector.py
│   │   ├── architecture_analyzer.py
│   │   └── visualizer.py
│   │
│   ├── intelligence/
│   │   ├── incremental_indexer.py
│   │   ├── test_recommender.py
│   │   ├── unused_symbol_detector.py
│   │   ├── snapshot_comparator.py
│   │   └── report_generator.py
│   │
│   ├── storage/
│   │   ├── database.py
│   │   ├── repositories.py
│   │   ├── graph_repository.py
│   │   └── snapshot_repository.py
│   │
│   └── ui/
│       ├── home.py
│       ├── repository_view.py
│       ├── explorer.py
│       ├── impact_view.py
│       ├── architecture_view.py
│       ├── complexity_view.py
│       └── comparison_view.py
│
├── examples/
│   └── demo_repository/
│
├── tests/
│   ├── fixtures/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   ├── performance/
│   └── ui/
│
├── docs/
│   ├── IMPLEMENTATION_PLAN.md
│   ├── REFERENCE_RESEARCH.md
│   ├── ARCHITECTURE.md
│   ├── ARCHITECTURE_DECISIONS.md
│   ├── TECHNICAL_RISKS.md
│   ├── EVALUATION.md
│   ├── LIMITATIONS.md
│   └── INTERVIEW_GUIDE.md
│
├── data/
├── .streamlit/
├── .github/workflows/
├── README.md
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
└── .gitignore
```

Modify structure only when justified.

Do not create empty files or unnecessary layers.

---

# PART 22 – REQUIRED DEMO AND TEST FIXTURES

Create a genuine Python demonstration repository containing:

- Authentication functions.
- Token validation.
- Session management.
- Controllers.
- Service functions.
- Class inheritance.
- Instance methods.
- Recursive functions.
- Circular imports.
- Nested functions.
- Async functions.
- Imported aliases.
- Duplicate function names.
- Unrelated code.
- Test functions.

Expected relationships:

```text
handle_login → login_user

login_user → verify_token

refresh_session → verify_token
```

Starting from `verify_token` at depth 2 must return:

Depth 1:
- login_user
- refresh_session

Depth 2:
- handle_login

An unrelated function must not appear.

Add other fixtures to test:
- Class inheritance.
- `self.method()` calls.
- Decorators.
- Recursive calls.
- Circular imports.
- Ambiguous imports.
- Unresolved calls.
- Syntax errors.
- Snapshot modifications.

All graph relationships must be generated by the real analyzer.

Never hardcode expected production graph output.

---

# PART 23 – TESTING REQUIREMENTS

Use:
- Pytest.
- pytest-cov.
- Streamlit AppTest.
- Ruff.
- mypy.

Create comprehensive tests.

Test each module independently and then test the complete analysis pipeline.

### AST
- Functions.
- Nested functions.
- Async functions.
- Classes.
- Methods.
- Decorators.
- Properties.
- Annotations.
- Source locations.

### Resolution
- Imports.
- Aliases.
- Relative imports.
- Packages.
- Class methods.
- Inheritance.
- Qualified calls.
- Function references.
- Dynamic and unresolved calls.

### Graph
- Node identity.
- Edge identity.
- Relationship directions.
- Adjacency.
- Reverse adjacency.
- BFS.
- DFS.
- Tarjan SCC.
- Path reconstruction.
- Cycles.

### Advanced modules
- Incremental indexing.
- Snapshot comparison.
- Test recommendations.
- Unused-symbol candidates.
- Complexity metrics.
- Architecture rules.
- Report generation.

### Persistence
- Initialization.
- Persistence.
- Foreign key integrity.
- Transactions.
- Rollback.
- Snapshot creation.
- Repository deletion.

### Security
- Invalid URLs.
- Redirect validation.
- ZIP traversal.
- Absolute paths.
- Symlinks.
- Oversized files.
- Malformed archives.
- SQL injection.
- Unsafe source execution.
- Temporary file cleanup.

### UI
- Streamlit startup.
- Demo loading.
- Repository selection.
- Symbol search.
- Impact display.
- Architecture view.
- Error states.

Target at least 85% coverage for the core analysis and graph modules where practical.

Report actual measured coverage. Do not fabricate coverage numbers.

---

# PART 24 – THREE MANDATORY CODE VALIDATION ROUNDS

Run at least three distinct validation rounds, with a complete code review after each round.

## ROUND 1 – CORE ALGORITHM VALIDATION

Check:
- AST extraction.
- Scope analysis.
- Import resolution.
- Function resolution.
- Graph construction.
- BFS.
- DFS.
- Tarjan SCC.
- SQLite.

Run relevant unit and integration tests.

Inspect actual node and edge data.

Fix all project-owned errors.

Add regression tests for every corrected defect.

## ROUND 2 – INTEGRATED PRODUCT VALIDATION

Run the complete application.

Test:

1. GitHub import.
2. ZIP import.
3. Demo loading.
4. Repository analysis.
5. Symbol search.
6. Dependency visualization.
7. Impact analysis.
8. Circular dependency detection.
9. Architecture statistics.
10. Complexity analysis.
11. Test recommendations.
12. Incremental indexing.
13. Snapshot comparison.
14. Report exports.
15. CLI.

Analyze the CodeGraph repository itself.

Identify false relationships and missing relationships through manually checked examples.

Inspect UI behavior, exceptions and persistence.

Fix issues and repeat failed tests.

## ROUND 3 – CLEAN ENVIRONMENT REGRESSION

Create a fresh virtual environment and database.

Install all dependencies from the pinned files.

Run the application and full test suite again.

Test:
- Core demo.
- Self-analysis.
- Clean database initialization.
- Repository deletion.
- Persistence after restart.
- Docker build.
- Docker startup.
- Data volume persistence.
- Final README commands.

Run the complete test suite again.

## Additional validation if needed

If any module has incomplete functionality, weak test coverage, incorrect results or unresolved critical defects:

1. Return to the implementation.
2. Correct the underlying module.
3. Create additional tests.
4. Run the failed test.
5. Run the relevant validation round again.
6. Run the final regression suite.

Do not stop merely because three rounds were attempted.

The objective is a passing, verified project, not just three test reports.

Never report a test as passing without executing it.

---

# PART 25 – SELF-ANALYSIS AND PERFORMANCE EVALUATION

CodeGraph must analyze its own Python source code.

This is a mandatory dogfooding test.

Use the actual repository import and analysis pipeline.

Verify:
- Own modules.
- Functions.
- Classes.
- Internal imports.
- Function calls.
- Dependency graph.
- Circular imports.
- Potential architectural hotspots.

Manually verify selected relationships.

Do not assume self-analysis is correct merely because the application generated output.

Also create deterministic synthetic repositories at increasing sizes.

Measure:
- File counts.
- Symbol counts.
- Edge counts.
- Parsing duration.
- Resolution duration.
- Graph construction duration.
- BFS duration.
- SCC duration.
- Incremental indexing duration.
- Database operations.

Report actual measurements and environment information.

Do not invent performance claims.

Do not introduce multiprocessing or distributed execution without demonstrated need.

---

# PART 26 – COPILOT AI CREDIT AND TOKEN POLICY

The requested working allocation is at least **60 AI Credits**, with a maximum budget of **120 AI Credits**.

This is a substantial engineering assignment. Use capable reasoning for:
- Architecture validation.
- AST design.
- Scope-aware resolution.
- Graph algorithms.
- Incremental indexing.
- Testing strategy.
- Complex debugging.
- Security review.
- Final validation.

Use efficient execution for routine changes and simple documentation.

Do not artificially generate work just to consume credits.

If the implementation is already complete below 60 credits, use additional reasoning only for meaningful work such as:
- Independent code review.
- Adversarial test design.
- Missing edge-case tests.
- Performance validation.
- Security inspection.
- README reconciliation.
- Algorithm correctness review.

If there is no meaningful remaining work, do not waste credits. Report actual consumption if telemetry exists.

Never intentionally exceed 120 credits.

GitHub AI Credits are based on model pricing and token use. Do not claim exact consumption when the interface does not expose it.

Avoid:
- Repeated repository inspection.
- Regenerating working modules.
- Duplicate AI agents.
- Unnecessary model switching.
- Repeated searches for verified dependencies.
- LLM calls for deterministic algorithms.
- Redundant test runs without a purpose.
- Large explanations of unchanged files.

Use local scripts for repeatable calculations and tests.

Preserve context and reuse interfaces established earlier.

Do not compromise correctness, security, important features or testing merely to save a small number of credits.

---

# PART 27 – DOCUMENTATION REQUIREMENTS

Create a detailed professional README.md including:

1. Project overview.
2. Problem statement.
3. Product goals.
4. Full feature list.
5. Architecture diagram.
6. Technology choices.
7. Reference-project research.
8. Installation requirements.
9. Virtual environment setup.
10. Dependency installation.
11. GitHub repository import.
12. ZIP upload.
13. Demo usage.
14. AST extraction.
15. Import resolution.
16. Function-call resolution.
17. Graph representation.
18. BFS.
19. DFS.
20. Tarjan SCC.
21. Architecture analysis.
22. Test recommendations.
23. Complexity analysis.
24. Incremental indexing.
25. Snapshot comparison.
26. Unused-symbol detection.
27. CLI commands.
28. Report exports.
29. Database design.
30. UI guide.
31. Testing.
32. Docker.
33. Deployment.
34. Security.
35. Evaluation results.
36. Known limitations.
37. Future roadmap.
38. Reference projects and attribution.

Include actual working commands.

Create meaningful Mermaid diagrams.

Do not invent screenshots.

Add placeholders until real screenshots exist.

Create a complete `docs/INTERVIEW_GUIDE.md` with at least 30 technically accurate interview questions and answers tied to actual source files and functions.

Create `docs/LIMITATIONS.md` explaining static-analysis limitations.

Create `docs/EVALUATION.md` containing the results of all three validation rounds.

Create a project contribution section explaining actual engineering decisions and implementation.

---

# PART 28 – STRICT EXCLUSIONS

Do not implement:
- LLM chatbot.
- RAG.
- GraphRAG.
- Embeddings.
- Vector databases.
- AI agent frameworks.
- Automated source-code edits.
- Neo4j.
- NetworkX.
- React.
- Node.js.
- Separate frontend and backend.
- Microservices.
- Kubernetes.
- Runtime execution of imported code.
- Unnecessary enterprise features.

Keep CodeGraph deterministic and explainable.

---

# PART 29 – DEFINITION OF DONE

The application is complete only when:

- Architecture is validated before coding.
- Reference research is documented.
- All project files exist.
- GitHub import works.
- ZIP import works safely.
- Python AST extraction works.
- Scope-aware import and call resolution works for documented patterns.
- Graph construction works.
- BFS impact analysis works.
- DFS path exploration works.
- Tarjan SCC works.
- Module architecture analysis works.
- Complexity metrics work.
- Test recommendations work.
- Incremental indexing works.
- Snapshot comparison works.
- Potentially unused-symbol detection works.
- CLI works.
- Reports export correctly.
- Streamlit interface works.
- SQLite persistence works.
- CodeGraph self-analysis has been executed and inspected.
- At least three distinct validation rounds have been performed.
- Critical defects have been fixed.
- Final regression tests pass.
- Docker is verified.
- README is complete.
- Interview guide is complete.
- Limitations are documented.
- No fabricated metrics or test results exist.

At completion, provide a detailed engineering report containing:

1. Project summary.
2. Directory structure.
3. Main modules.
4. Features implemented.
5. Algorithms implemented.
6. Actual graph outputs.
7. Self-analysis results.
8. Three validation-round reports.
9. Test counts and coverage.
10. Performance results.
11. Docker results.
12. Security review.
13. Known limitations.
14. Remaining issues.
15. Exact setup and run instructions.
16. Actual Copilot usage where visible.

---

# PART 30 – BEGIN DEVELOPMENT

Start by inspecting the current repository.

Check its actual default branch instead of assuming `main`.

Verify the environment.

Research the reference projects.

Prepare the technical plan.

Validate the plan independently before implementation.

Then implement all planned features in manageable milestones.

Do not stop after producing the architecture.

Do not stop after creating the files.

Do not stop after the first successful application launch.

Build, run, test, inspect, correct and repeat until all acceptance criteria are satisfied.

If the development environment fails, report the real blocker. Never manufacture success.

**FINAL OBJECTIVE: Deliver an advanced, professional Python code-intelligence product that combines static analysis, graph algorithms, change-impact analysis, architecture exploration, incremental indexing and evidence-backed testing into one reliable application. The software must be fully testable, well documented, independently implemented and defensible in product-based company SDE interviews.**
