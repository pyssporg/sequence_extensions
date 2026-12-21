---
id: INFO-055
type: info
title: Futures module paths and extension seams
summary: The three public module paths — recursive_future, recursive_graph, and recursive_pool — the 16-name package facade, the three-name umbrella re-exports, and the private `_internal` boundary with no supported subclass or dispatch hooks
date: 2026-12-18
status: current
---

# Futures module paths and extension seams

## Purpose

The engineer extending the futures package or choosing an import path uses this node for module-path facts, umbrella re-exports, and the extension boundary; without it, private modules or methods look public.

---

`sequence_extensions.futures.recursive_future`, `.recursive_graph`, and `.recursive_pool` are the three public module paths; each exports its own `__all__`. `recursive_future.py` exports `AttemptPolicy`, `RecursiveFuture`, `UnavailableInputError`, and `unpack`; `recursive_graph.py` exports `CycleError`, `Edge`, `FailureOrigin`, `GraphShape`, `RecursiveGraph`, `dependency_graph`, `iter_postorder`, `snapshot`, and `validate`; `recursive_pool.py` exports `BusyStepError`, `Evaluation`, and `RecursivePool`. The package root re-exports all 16 names (`packages/futures/src/sequence_extensions/futures/__init__.py:1`). The umbrella re-exports only `RecursiveFuture`, `RecursivePool`, and `AttemptPolicy` — not the graph surface, helpers, value types, or errors (`packages/umbrella/src/sequence_extensions/__init__.py:1`). There are no other public modules and no compatibility module paths.

The private tier is `sequence_extensions.futures._internal` (`core`, `state`, `outcome`, `arguments`, `policy`, `attempt`, `engine`, `child`, `timeout`, `errors`, `claims`, `evaluation`, `resolution`, `wait_graph`, `invalidation`). It holds the shared attempt engine (`engine.py` plus `attempt.py`, `child.py`, and `timeout.py`), atomic step state (`state.py`), resolver (`resolution.py`), wait graph (`wait_graph.py`), claims (`claims.py`), evaluation (`evaluation.py`), argument rules (`arguments.py`), and the weak reverse-edge registry for eager downstream invalidation (`invalidation.py`). `_internal` modules import no public futures module, and no consumer imports `_internal`; the public import direction is core <- future <- graph <- pool. `RecursiveFuture(process=True)` runs each attempt in a fresh `spawn` child with per-attempt timeout kill, retries and delay, attempt reporting, and cancellation, without exposing a separate module path.

`GraphShape` and its companion names live in `recursive_graph.py`: a read-only snapshot with `roots`, `nodes` in post-order, `edges` of kind `declared` or `returned`, and `dependents`; `GraphShape.snapshot(roots, dependencies=None)` and its alias `snapshot` accept a dependency lookup for arbitrary nodes, as do `RecursiveGraph(roots, *, dependencies=None)`'s traversal, shape, render, and to_dict. `GraphShape.render()` yields deterministic ASCII in dependency -> dependent direction and `to_dict()` JSON-friendly indices and dataflow edges; neither executes, resolves, or starts an evaluation, and plain `concurrent.futures.Future` values never appear. The graph module imports nothing from flow.

`flow` is the only runtime consumer and imports public futures names only (`RecursiveFuture`, `RecursivePool`, `validate`), never `_internal` or private methods. There is no supported subclass, override, or dispatch hook contract: the three public surfaces' documented methods are the extension boundary, and private methods, hooks, and `_internal` modules are not stable API. Stable across minor releases within the 5.x surface; `_internal` internal.
