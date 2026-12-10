# flow — package breakdown

## Purpose

The engineer or agent changing the flow executor uses this front door to reach its capabilities, architecture, implementation, verification, and operation; without it, flow facts split between the umbrella store and the package with no owning surface.

## Intent

Why the package exists beside the graph substrate, and what it refuses to become, is owned by [Why flow exists](00-intent/why-flow-exists.md) `INFO-056`; the product-wide vision stays in the [umbrella intent](/packages/umbrella/docs/breakdown/00-intent/vision.md).

## Scope

This store owns the flow executor: `@node`, `execute_flow`, `gather`, `Run`, `RunOptions`, `NodePolicy`, the JSON-lines run log, planning, and the process pool. The engine has zero runtime dependencies, depends on `sequence_extensions.graph`, and never imports the runner or the GUI. Product capabilities live here; cross-package facts stay in the [umbrella breakdown](/packages/umbrella/docs/breakdown/README.md).

## Public interface

Import the engine from `sequence_extensions.flow`. Its 29-name `__all__` centres on `node`, `execute_flow`, `gather`, `Run`, `RunOptions`, `NodePolicy`, `NodeFunction`, `FlowFuture`, `RunLog`, and the planning symbols `plan_document`, `plan_manifest`, `plan_schema`, `apply_override`, and `execute_plan`. The package has no console entry point; the full per-symbol list is [`reference.md`](/packages/flow/docs/reference.md), and the `flow-plan/2` schema belongs to `sequence_extensions.schemas`, not to the GUI.

## Architecture

One node primitive over the graph substrate: `@node` wraps a plain function with retry, backoff, and timeout policy plus `.submit()`; futures passed as arguments are dependency edges; `execute_flow` opens one run with one pool and one log. The run log is the executed truth of a run, and planning produces the `flow-plan/2` wire contract without executing a node. The moved leaves own the detail: [Flow engine](02-architecture/flow-engine-decorators-over-the-graph-substrate.md) `INFO-011` for the execution model, [Node body and future consumption](02-architecture/node-body-and-future-consumption.md) `INFO-015`, [Flow-plan/2](02-architecture/flow-plan-2-is-the-wire-contract.md) `INFO-049`, and [Engine internal components](02-architecture/engine-internal-components.md) `INFO-054` for the subpackage seams.

## Implementation

The source is `/packages/flow/src/sequence_extensions/flow/`, which holds the execution, planning, recording, and configuration seams, and `/packages/flow/src/sequence_extensions/schemas/`. The distribution is `sequence-extensions-engine`, declared in `/packages/flow/pyproject.toml`; the JSON Schema ships as package data, and [Which files make up the package](03-implementation/which-files-make-up-the-package.md) `INFO-055` owns the per-file map.

## Verification

The suite is `/packages/flow/tests/`; run `pytest packages/flow/tests`. The workspace pytest config registers the `level_unit`, `level_component`, `level_integration`, `level_system`, and `flaky_timing` markers. [How the flow suite is organised](04-verification/how-the-flow-suite-is-organised.md) `TEST-005` owns the suite map and the current snapshot; [stress-hardening findings and dispositions](04-verification/stress-hardening-findings-and-dispositions.md) `INFO-014` owns the hardening record and its regression evidence.

## Operation

Install through the umbrella (`sequence-extensions-flow`) or directly with `pip install sequence-extensions-engine`. The schema artifact lives at `/packages/flow/src/sequence_extensions/schemas/flow-plan-2.schema.json`.

## Index

The execution leaves `CP-016`–`CP-027`, `CP-029`, `CP-030`, and `CP-056` are indexed in [execution](01-product/use-cases/execution/INDEX.md); inspection `CP-045`, `CP-049`, `CP-051`, `CP-055` in [inspection](01-product/use-cases/inspection/INDEX.md); planning `CP-031`–`CP-035` in [planning](01-product/use-cases/planning/INDEX.md). Architecture leaves are collected in [flow architecture](02-architecture/INDEX.md), implementation in [flow implementation](03-implementation/INDEX.md), and verification in [flow verification](04-verification/INDEX.md).
