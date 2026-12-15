# flow — package breakdown

## Purpose

The engineer or agent changing the flow executor uses this front door to reach its capabilities, architecture, implementation, verification, and operation; without it, flow facts have no owning surface and drift into product-wide notes.

## Intent

Why the package exists beside the futures library, and what it refuses to become, is owned by Why flow exists `INFO-056` and What flow refuses and the success measure `INFO-057`; the product-wide vision stays outside this package breakdown.

## Scope

This store owns the flow executor: `@node`, `gather`, `FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, `RunLog`, the JSON-lines run log, `flow-plan/3` graph documents, and process-backed attempts. The engine adds no third-party runtime dependency, depends only on `sequence_extensions.futures`, and declares nothing above it; the layer order, the one-way rule, and cross-package facts live in the repository architecture document. Product capabilities live here.

## Public interface

Import the engine from `sequence_extensions.flow`. Its `__all__` is exactly seven names: `node`, `gather`, `FlowGraph`, `FlowNode`, `FlowExecutor`, `Run`, and `RunLog`. The package has no console entry point; the full per-symbol list is `packages/flow/docs/reference.md`, and the `flow-plan/3` schema belongs to `sequence_extensions.schemas`.

## Architecture

One node primitive over the futures library: `@node` wraps a plain function with retry, backoff, timeout, and `auto_resolve` policy plus `.submit()`; node handles passed as arguments are dependency edges; a mutable `FlowGraph` is inspected and run by a `FlowExecutor` service with one pool and one log. The run log is the executed truth of a run, and export produces the `flow-plan/3` wire contract. The moved leaves own the detail: Flow engine — graph value, executor service, and the run log `INFO-011` for the execution model, Node body and future consumption `INFO-015`, Flow-plan/3 is the wire contract `INFO-049`, Engine internal components `INFO-054` for the subpackage seams, Flow policy and parameters `INFO-058`, and Flow run semantics and the run log `INFO-059`.

## Implementation

The source is `/packages/flow/src/sequence_extensions/flow/`, which holds the execution, planning, recording, and configuration seams, and `/packages/flow/src/sequence_extensions/schemas/`. The distribution is `sequence-extensions-engine`, declared in `/packages/flow/pyproject.toml`; the JSON Schema ships as package data, and Which files make up the package `INFO-055` owns the per-file map.

## Verification

The suite is `/packages/flow/tests/`; run `pytest packages/flow/tests`. The workspace pytest config registers the `level_unit`, `level_component`, `level_integration`, `level_system`, and `flaky_timing` markers. How the flow suite is organised `TEST-005` owns the suite map and the current snapshot; Stress-hardening findings and dispositions `INFO-014` owns the hardening record and its regression evidence.

## Operation

Install directly with `pip install sequence-extensions-engine`. The schema artifact lives at `/packages/flow/src/sequence_extensions/schemas/flow-plan-3.schema.json`.

## Navigation

Enter through this folder's `INDEX.md`; every folder's `INDEX.md` lists its direct children with IDs and one-line summaries. Product capabilities live under `01-product/use-cases/`, and the architecture, implementation, and verification layers each list their leaves in their folder's `INDEX.md`.
