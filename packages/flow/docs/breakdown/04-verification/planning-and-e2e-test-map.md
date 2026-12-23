---
id: TEST-006
type: test
title: Planning and e2e test map
summary: Flow graph-member, plan, pickling, example, and e2e golden test files and the concerns each proves
date: 2026-12-22
status: current
---

# Planning and e2e test map

## Purpose

The engineer judging a flow plan or e2e change uses this node to see which test file proves which
concern; without it, a green suite is mistaken for evidence that the changed behaviour is covered.

---

The runtime test map is (How the flow suite is organised) `TEST-005`; these files cover graph
members, plans, pickling, examples, and the committed e2e golden.

- `test_graph.py` proves `FlowGraph` and occurrence metadata members (`find`, `params`, `dependents`, `has_unresolved_nodes`, `blocked_frontier`), resolve snapshots derived from graph futures outcomes, future-handle lookup and executor operations, declared-graph cycle rejection at `construct`/`run`/`resolve` before execution, override target forms and invalidation, and plan read-only refusals. It also proves `GraphShape`-backed declared/returned dependents, construction-only returned occurrences, invalidation cleanup, pending-input preservation, exact `BaseException` propagation, and bare-container opacity.
- `test_plan_v4.py` proves current-only override/exploration round-trips, zero-body display restore, exact numeric tags, code-wins synchronization, stale identities, prerequisite-limited Resolve, fresh Execute, unconsumed-override failure, root reset, and old-marker refusal.
- `test_plan_binding.py` proves current root input binding (positional, keyword-only, defaults, reserved `plan` name) and required-input refusal.
- `test_parameter_policy_contracts.py` proves public `describe_parameters` descriptors and `arguments` fallback slots, `AttemptPolicy` runtime validation, and removal of flow parameter layouts and raw-argument caches while resolved parameter specs remain.
- `test_pickle_transport.py` proves the node-function pickle alias registration and import failure paths.
- `test_plan_schema.py` proves the current v4 draft 2020-12 artifact and rejection cases.
- `test_examples.py` proves the `overview`, `inspection`, `planning`, `graph_members`, `gather_shapes`, `policies`, `run_log`, `process_nodes`, `shared_pool`, `cancel`, `campaign`, and `cli` examples, including `gather`/`unpack` container and returned-work forms.
- `packages/flow/tests/e2e/test_flows.py:86` proves the committed reference logs and artifacts, determinism, and the separate regeneration phase.
- `packages/flow/tests/e2e/test_policy.py:77` proves the golden carries provenance and cannot be rewritten silently.
