---
id: INFO-049
type: info
title: Flow-plan/4 is the only plan wire contract
summary: Engine owns the current override-and-exploration schema; older plan markers fail explicitly
date: 2026-12-22
status: current
---

# Flow-plan/4 is the only plan wire contract

## Purpose

The engine maintainer or integration consumer uses this node to identify the only supported portable plan document and its authority boundary; without it, consumers could mistake cached display data or an old version for execution truth.

---

The engine supports only `flow-plan/4`, an override-and-exploration document. Its real `root` has id `0`; `parameters` authoritatively holds root input values. `overrides` holds exact-identity explicit parameter, partial-policy, and `auto_resolve` intent. `nodes` and `edges` are cached display data. `returned` records which composers were explored and which occurrences they returned. Gather occurrences have empty `params`.

The document contains no provisional results, outcomes, executor settings, or run metadata. Root policy, `auto_resolve`, effective node parameters, `read_only`, and `reason` are cached view data and never override current code. Strict display restore reproduces saved overrides and exploration with zero node-body calls and remains unvalidated. Before Resolve, Execute, or permitted automatic expansion, code synchronization recomposes necessary composition and applies explicit overrides with code-wins. Execute always recomposes fresh and writes the complete current log.

The codec supports primitives, `Path`, bytes and bytearrays, lists, tuples, dictionaries, sets, and frozensets. Integers with magnitude at most `9007199254740991` stay JSON numbers; larger integers use `$flow: "int"` with an exact decimal string. Every Python float uses `$flow: "float"` with `repr(value)`, preserving finite form, negative zero, and non-finite values. Raw non-finite JSON numbers and malformed tags fail.

Occurrence identity is the full `(name, path, instance)` tuple. Duplicate override or occurrence identities fail. Unsupported objects, cyclic containers, variadic signatures, non-direct returned work, non-flat gather templates, stale saved identities, and unconsumed Execute overrides fail explicitly. The normative schema is `packages/flow/src/sequence_extensions/schemas/flow-plan-4.schema.json:1`; `PlanDocument` performs current-only JSON dispatch and `StructuralPlanDocument` validates and decodes it. Every non-v4 marker fails with an unsupported-schema error before any node body.
