# flow — package breakdown
**Purpose and scope.** The engineer or agent changing the flow executor uses this front door to reach its capabilities, architecture,
implementation, verification, and operation; without it, flow facts have no owning surface and drift into product-wide notes. Why the
package exists beside the futures library, and what it refuses to become, is owned by Why flow exists `INFO-056` and What flow refuses and
the success measure `INFO-057`; the product-wide vision stays outside this package breakdown. This store owns `@node`, `gather`,
`FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, `RunLog`, the JSON-lines run log, `flow-plan/3` graph documents, and process-backed
attempts. The engine adds no third-party runtime dependency, depends only on `sequence_extensions.futures`, and declares nothing above it;
layer order, the one-way rule, and cross-package facts live in the repository architecture document.

**Interface, architecture, package.** Import from `sequence_extensions.flow`; `__all__` is exactly those seven names, with no console entry
point. The full per-symbol list is `packages/flow/docs/reference.md`; the `flow-plan/3` schema belongs to `sequence_extensions.schemas`. One node
primitive over the futures library: `@node` wraps a plain function with retry, backoff, timeout, and `auto_resolve` policy; calling it
returns a lazy `FlowNode` handle (`.submit()` remains a compatibility alias) and node handles passed as arguments are dependency edges;
`FlowExecutor` serves a mutable `FlowGraph` with one pool and one log, expanding and evaluating it lazily on resolve/run. The run log is the executed truth of a
run; export produces the `flow-plan/3` wire contract. Detail: Flow engine — graph value, executor service, and the run log `INFO-011`, Node body
and future consumption `INFO-015`, Flow-plan/3 is the wire contract `INFO-049`, Engine internal components `INFO-054`, Flow policy and parameters
`INFO-058`, Flow run semantics and the run log `INFO-059`. Source `packages/flow/src/sequence_extensions/flow/` (execution, planning, recording,
configuration seams) and `packages/flow/src/sequence_extensions/schemas/`. Distribution `sequence-extensions-engine` (declared in
`packages/flow/pyproject.toml`); schema ships as package data; Which files make up the package `INFO-055` owns the per-file map; install `pip
install sequence-extensions-engine`; schema artifact `packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json`.

**Verification and navigation.** The suite is `packages/flow/tests/`; run `pytest packages/flow/tests`; workspace pytest config registers
`level_unit`, `level_component`, `level_integration`, `level_system`, and `flaky_timing`. How the flow suite is organised `TEST-005` owns
the suite map and current snapshot; Stress-hardening findings and dispositions `INFO-014` owns the hardening record and regression evidence.
Enter through this folder's `INDEX.md`; every folder's `INDEX.md` lists its direct children with IDs and one-line summaries. Product
capabilities live here under `01-product/use-cases/`; architecture, implementation, and verification list leaves in their `INDEX.md`.
