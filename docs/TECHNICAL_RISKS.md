# Technical risks

| Risk | Mitigation | Remaining limitation |
|---|---|---|
| Dynamic Python defeats static resolution | Resolve only explicit, unique lexical/import bindings; expose unresolved calls | Runtime dispatch and reflection remain unknown |
| Same names in different lexical scopes | Stable path + qualified lexical name + kind IDs | Dynamic rebinding is not modeled |
| Python package layouts vary | Build an index for package and `src/` layouts; resolve only indexed modules | Namespace packages and complex packaging conventions may be ambiguous |
| Malicious archives exhaust disk or escape paths | Reject traversal, absolute paths and symlinks; cap size and member count | Limits should be configurable only with careful threat review |
| GitHub import can receive malicious responses | HTTPS host allowlist, redirect validation, finite timeouts and download cap | Public API/archive availability and rate limits remain external |
| Large graphs overwhelm UI | Focused graph selection, deterministic caps, searchable tables | Browser rendering still has practical node/edge limits |
| Incomplete incremental invalidation creates stale edges | Immutable snapshots and cross-file resolution rebuild | Initial implementation may parse all files pending proven cache reuse |
| Parser-version changes alter extracted structure | Record analyzer and Python versions per snapshot | Cross-version comparisons may report structural changes |
| SQLite file corruption or interrupted writes | Foreign keys and transactions; preserve prior completed snapshot | No distributed/multi-user concurrency guarantees |
| Dependency versions drift or have advisories | Pin direct dependencies and test clean installs | Advisory service not available in this environment; review lock/update cadence |
| Research repository license metadata is incomplete | No code reuse; attribute URLs and disclose unknown licenses | Legal review required before any future code reuse |
