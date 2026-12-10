# flow — package breakdown

## Purpose

The engineer or agent changing the flow executor uses this front door to reach its capabilities, architecture, implementation, verification, and operation; without it, flow facts split between the umbrella store and the package with no owning surface.

---

## Scope

This store owns the flow executor: `@node`, `execute_flow`, `gather`, `Run`,
`RunOptions`, `NodePolicy`, the JSON-lines run log, planning, and the process
pool. The engine has zero runtime dependencies, depends on
`sequence_extensions.graph`, and never imports the runner or the GUI. Product
capabilities live here; cross-package facts stay in the umbrella breakdown at
[`/packages/umbrella/docs/breakdown/README.md`](/packages/umbrella/docs/breakdown/README.md).

## Public interface

Import the engine from `sequence_extensions.flow`. Its 30-name `__all__` centres
on `node`, `execute_flow`, `gather`, `Run`, `RunOptions`, `NodePolicy`,
`NodeFunction`, `FlowFuture`, `RunLog`, and the planning symbols
`plan_document`, `plan_manifest`, `plan_schema`, `apply_override`, and
`execute_plan`. The package has no console entry point. The full per-symbol list
is [`reference.md`](/packages/flow/docs/reference.md). The `flow-plan/2` schema belongs to
`sequence_extensions.schemas` (`flow-plan-2.schema.json`), not to the GUI.

## Architecture

One node primitive over the graph substrate: `@node` wraps a plain function with
retry, backoff, and timeout policy plus `.submit()`; futures passed as arguments
are dependency edges; `execute_flow` opens one run with one pool and one log. The
run log is the executed truth of a run. Planning produces the `flow-plan/2` wire
contract without executing a node. The moved leaves carry the detail:

1. **INFO-011** — the [flow engine](/packages/flow/docs/breakdown/02-architecture/flow/flow-engine-decorators-over-the-graph-substrate.md)
   owns the execution model, the run boundary, and the run log.
2. **INFO-015** — the [node-body contract](/packages/flow/docs/breakdown/02-architecture/flow/node-body-and-future-consumption.md)
   bars a body from consuming a pending future in place.
3. **INFO-049** — [flow-plan/2](/packages/flow/docs/breakdown/02-architecture/flow/flow-plan-2-is-the-wire-contract.md)
   is the only schema the GUI validates, and the engine owns it.

## Implementation

The source is `/packages/flow/src/sequence_extensions/flow/` (execution,
planning, recording, and configuration seams) and
`/packages/flow/src/sequence_extensions/schemas/`. The distribution is
`sequence-extensions-engine`, declared in `/packages/flow/pyproject.toml`. The
JSON Schema ships as package data under `sequence_extensions.schemas`.

## Verification

The suite is `/packages/flow/tests/`; run `pytest packages/flow/tests`. The
workspace pytest config registers the `level_unit`, `level_component`,
`level_integration`, `level_system`, and `flaky_timing` markers. The
stress-hardening record and its regression evidence are INFO-014 below.

## Operation

Install through the umbrella (`sequence-extensions-flow`) or directly with
`pip install sequence-extensions-engine`. The schema artifact lives at
`/packages/flow/src/sequence_extensions/schemas/flow-plan-2.schema.json`.

## Index

The execution leaves `CP-016`–`CP-027`, `CP-029`, `CP-030`, and `CP-056` are
indexed in [core execution](/packages/flow/docs/breakdown/01-product/use-cases/core/execution/INDEX.md).

The inspection leaves `CP-045`, `CP-049`, `CP-051`, and `CP-055` are indexed in
[core inspection](/packages/flow/docs/breakdown/01-product/use-cases/core/inspection/INDEX.md).

The planning leaves `CP-031`–`CP-035` are indexed in
[core planning](/packages/flow/docs/breakdown/01-product/use-cases/core/planning/INDEX.md).

The architecture leaves `INFO-011`, `INFO-015`, and `INFO-049` are collected in
[flow architecture](/packages/flow/docs/breakdown/02-architecture/flow/README.md).

The stress-hardening record `INFO-014` is
[stress-hardening findings and dispositions](/packages/flow/docs/breakdown/04-verification/stress-hardening-findings-and-dispositions.md).
