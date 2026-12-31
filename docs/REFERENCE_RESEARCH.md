# Reference research

Research performed against the public project repositories and their READMEs on
2026-12-31. CodeGraph is an independent implementation; no reference source code
is copied.

| Project | Repository | Capabilities and useful lessons |
|---|---|---|
| Pyan3 | [Technologicat/pyan](https://github.com/Technologicat/pyan) | Static Python object-use and call graphs with text and graph-oriented output. Its README characterizes analysis as superficial; keep edges explainable and make unsupported cases visible instead of implying whole-program certainty. Repository metadata reports GPL-2.0. |
| PyCG | [vitsalis/PyCG](https://github.com/vitsalis/PyCG) | Static call graphs without importing or executing analyzed code; tracks function/class values. Separate declaration extraction from binding and resolution, and treat static dispatch as necessarily incomplete. Repository metadata reports Apache-2.0. |
| Grimp | [seddonym/grimp](https://github.com/seddonym/grimp) | Python module import graph queries, including direct/indirect dependencies and cycles. Keep module-level edges distinct from symbol calls and make upstream/downstream queries first-class. |
| pydeps | [davidfstr/pydeps](https://github.com/davidfstr/pydeps) | Visualizes module dependencies from Python source. Filter and scope visualization so repository-scale graphs remain usable. |
| GitNexus | [nxpatterns/gitnexus](https://github.com/nxpatterns/gitnexus) | Codebase indexing, symbol relationships, navigation, impact analysis and change detection. Adopt evidence-backed navigation and impact workflows, not its browser/Node.js architecture or agent features. Repository metadata reports NOASSERTION; no code is reused. |
| CodeGraph (FalkorDB) | [codegraph-ai/CodeGraph](https://github.com/codegraph-ai/CodeGraph) | Persistent semantic code graph, symbol search and cross-reference workflows. Prefer stable identifiers and explicit relationships; deliberately exclude its multi-language parser, graph database, plugins and MCP service stack. Repository metadata reports Apache-2.0. |
| Sourcetrail | [CoatiSoftware/Sourcetrail](https://github.com/CoatiSoftware/Sourcetrail) | Interactive source navigation and cross-reference graph design. Keep graph exploration tied to source locations. The repository is archived and reports GPL-3.0. |

## Selected ideas

- Separate module imports from function calls and class inheritance.
- Store source file/line evidence on relationships and show analysis warnings.
- Provide both graph visualization and searchable symbol navigation.
- Use reverse edges for impact analysis, and report dependency paths.
- Analyze snapshots deterministically; distinguish structural comparison from
  semantic equivalence.

## Deliberately excluded

No imported or executed source code, dynamic dispatch claims, graph database,
browser/Node.js implementation, LLM/RAG, editor plugins, runtime tracing, or
copying of reference implementation code. The AST analyzer documents unsupported
dynamic imports, reflection, monkey-patching and ambiguous dispatch.

## License and attribution

Projects are linked and described for research only. Repository license metadata
is noted above where available; it is not legal advice. Grimp and pydeps
metadata could not be verified from the repository API during research, and no
license conclusion is asserted here. No source was copied or redistributed.
Using a project as a conceptual reference does not remove the need to inspect
its complete license and notices before redistributing any of its code.
