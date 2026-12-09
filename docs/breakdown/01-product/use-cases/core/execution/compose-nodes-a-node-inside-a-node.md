---
id: CP-030
type: capability
title: Compose nodes — a node inside a node
summary: A reusable node tree runs as a step in a larger node tree — one run, one log, future-first fan-out, and composite policy for the subtree
date: 2026-10-21
status: current
---

# Compose nodes — a node inside a node

## Purpose

The team reusing a sub-workflow uses this capability to run it as one step in a
larger campaign; without it, the sub-workflow cannot stay runnable on its own or
keep one complete record when nested.

---

A reusable sub-workflow — a calibration campaign, a report phase, a model build
— runs as one step in a larger campaign, stays runnable on its own, keeps one
complete record when nested, and may itself contain another while several run
concurrently.

**The request** is "reuse this sub-workflow as one step in a larger campaign."

**The goal** is to get retry and wall-budget policy for the whole sub-workflow
without repeating it on each inner node, and to keep the sub-workflow runnable
on its own.

**The observable outcome** is that a composite is an ordinary `@node` that
calls or submits other nodes, with the whole tree one run, one pool, and one
log and no second run or log opened.

1. Node records carry `path` and `parent_attempt` so the nesting is visible
   without separate run files.
2. A node may return a value or a future, a returned `submit()`/`gather(...)`
   future is awaited by that node's attempt while the worker is freed for
   other work, and `.result()` on an incomplete future inside a node body
   (root or worker) raises with guidance instead of deadlocking.
3. `gather(value)` resolves every future inside a value without
   `.result()`, preserving container shape including dicts and nesting, and
   the result can be returned or passed to a dependent node.
4. A composite's `retries` and `timeout` apply to the returned future as a
   whole, a failure is recorded once for the composite attempt and once for
   the failing child, and a retry re-executes the subtree with a new
   `parent_attempt`.
5. A composite timeout drops late records from its abandoned subtree so only
   the composite attempt is recorded.
6. `execute_flow` is top-level only, so calling it inside an active run
   raises while a host runs a sub-workflow on its own at the top level.
7. Concurrent fan-out from a submitted composite works at `max_workers=1`
   without a second pool.
8. Reference-mode logs stay byte-identical for identical nested fan-out with
   node records ordered by `path`, `parent_attempt`, attempt, and inputs.
9. Process workers cannot submit or return live futures, so process-mode
   fan-out is built in the parent process.

**The evidence** is `tests/flow/test_nested.py` — three-level nesting,
submitted composite fan-out at `max_workers=1`, inline fan-out on a worker,
gather forms + dependent node, composite retry/timeout/failure, pending-subtree
drain, container-of-futures rejection, fixed-clock nested fan-out;
`tests/flow/test_node.py` — submit inside a worker fans out; blocking on a
future in a worker raises; incomplete plain-future return and plain-future
dependency; exported future types; node policy and defaults;
`tests/flow/test_run.py` — one log for nested nodes, nested
`path`/`parent_attempt`, node defaults across a nested tree, fixed-clock nested
stability; `tests/flow/test_process_pool.py` — the test
`test_execute_flow_inside_process_worker_is_rejected`.

**Where it fits.** Concurrent runs at the top level are
(Run flows concurrently in one process) `CP-023`; the run record's
shape is (Audit a run) `CP-020`; determinism of the comparison is
(Verify two runs executed identically) `CP-025`.

**Where it strains.** How the need is met belongs to
(Shipped surface) `INFO-002` and (Engine design) `INFO-011`, and
implementation rationale is (Composition decision) `DR-018` (with
(One-node run boundary) `DR-017`).
