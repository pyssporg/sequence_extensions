---
id: IMP-039
type: imp
title: Simplify the flow module around FlowSession
summary: One session for inspection, overrides, baseline export, and a fresh run
date: 2026-12-09
status: suggested
---

# Simplify the flow module around FlowSession

## Purpose

The maintainer deciding whether to replace the fragmented plan, resolve, and execute surface uses this item to bound the overhaul; without it, the module keeps three entry points and no single inspection session.

---

The module splits one job across `plan_document`, `apply_override`, and `execute_flow`. The overhaul replaces that surface with `FlowSession` and makes `auto_resolve` the single inspection policy; the project has no users, so no compatibility layer is kept.

```python
with FlowSession(node, *args, **kwargs) as flow:
    flow.resolve()                           # declared auto_resolve frontier
    flow.resolve("train")                    # transient manual, runs its closure
    flow.set_auto_resolve("train")           # persist node + prerequisites
    flow.override("train", params={"n": 5})  # settable parameters only
    flow.resolve()                           # marks + overrides applied
    flow.export()                            # effective auto_resolve + params
    run = flow.run()                         # fresh run, ignores auto_resolve
    # flow.reset("train")                    # optional: back to the declared value
```

The change has seven parts:

1. `FlowSession` owns one flow construction and exposes `resolve`, `set_auto_resolve`, `override`, `reset`, `export`, and `run`.
2. `resolve()` builds the graph and runs every reachable `auto_resolve` node, returning `FlowResolution{document, records, blocked}`; `resolve(selector)` runs that selector's prerequisite closure and no descendants.
3. `set_auto_resolve(selector)` marks the selected node and its prerequisite closure `auto_resolve=True`, so a later `resolve()` and the exported plan reproduce the scope.
4. `override(selector, params=...)` edits only the parameters the plan exposes as settable; `reset()` clears every session override and returns to the declared or base values, while `reset(selector)` clears one.
5. `export(path=None)` emits a `flow-plan/3` document carrying the effective `auto_resolve` and the parameter overrides, and writes it when a path is given; resolved values never enter the document.
6. `run()` executes the full flow with the overrides and ignores `auto_resolve`; it returns `Run` and writes the run log.
7. The public flow surface is `@node`, `gather`, `FlowSession`, `FlowResolution`, `Run`, and `RunLog`. Everything else moves:

| Removed | New home |
|---|---|
| `execute_flow` | `FlowSession(...).run()` |
| `plan_document` | `FlowSession(...).resolve()` |
| `execute_plan` | `FlowSession.from_plan(...).run()` |
| `apply_override` | `FlowSession.override(...)` |
| `plan_manifest` | `FlowResolution.manifest()` |
| `diff_plans` | `FlowResolution.diff(other)` |
| `run_flow`, `HeadlessRun` | `.from_module(...)` / `.from_path(...)` |
| module loading and node scan | `.from_path(...)`, `.discover(...)` |
| plan validation and schema | `.validate(...)`, `.plan_schema()` |
| `RunOptions`, `NodePolicy` | keyword options; policy on `@node` and the plan |
| `NodeIdentity` | a name, a plan node entry, or `name` + path/instance |
| `jsonable` | `FlowResolution.to_dict()` / `Run.to_dict()` |
| `ProcessGraphPool` | `process=True` |
| `RunContext`, `current_run`, `FlowFuture`, `FlowOutcome` | internal |
| `node_key`, `validate_node_policy`, constants | internal |

`FlowSession` gains `from_module`, `from_path`, and `from_plan` constructors plus `discover`, `validate`, and `plan_schema`; options are keyword arguments. `FlowResolution` owns `manifest`, `diff`, and `to_dict`; `Run` owns `to_dict`. The graph substrate (`GraphFuture`, `GraphPool`) stays a separate low-level package, not part of the flow session.

Node shape: a cheap composite declares `auto_resolve`; an expensive node omits it. The session sees exactly the graph a run would execute.

```python
from sequence_extensions.flow import gather, node

@node(auto_resolve=True)
def load_case(case_id):
    rows = [parse_row.submit(case_id, i) for i in range(3)]
    return gather(rows)

@node(auto_resolve=True)
def parse_row(case_id, index):
    return {"case": case_id, "row": index}

@node
def train(rows, epochs=1):
    return {"epochs": epochs, "rows": len(rows)}

@node
def campaign(cases):
    loaded = [load_case.submit(case_id) for case_id in cases]
    return train.submit(gather(loaded))
```

`resolve()` runs `load_case` and `parse_row`; `train` stays blocked. `resolve("train")` runs its closure and accepts the wait; `set_auto_resolve("train")` persists that scope.

A baseline session persists the scope before exporting:

```python
from sequence_extensions.flow import FlowSession

with FlowSession(campaign, ["c1", "c2"], max_workers=1) as flow:
    flow.resolve()                               # cheap frontier
    flow.resolve("train")                        # transient; runs the closure
    flow.set_auto_resolve("train")               # persist train + prerequisites
    flow.override("train", params={"epochs": 5}) # settable only
    flow.resolve()                               # marks + override applied
    flow.export("baseline.json")                 # effective auto_resolve + params
    run = flow.run()                             # fresh; log written
```

A probe without `set_auto_resolve` exports the parameter change but not the manual scope; `flow.reset()` restores the declared value.

The session is the only public entry point; it calls the internal plan and run paths, not a second execution model. `flow-runner`, the GUI, and the examples move to the session.

The change re-expresses the execution leaves `CP-016`..`CP-030` and the GUI leaves `CP-036`..`CP-044` against the session, serves `CP-045`..`CP-051`, retires `CP-052`, and supersedes (Show nested composite nodes) `IMP-031` and (Expose flow internals before a full run) `IMP-038`.

Risks: `auto_resolve` is both a safety claim and a persisted inspection scope; `set_auto_resolve` can authorize an expensive prerequisite path. No `max_nodes` leaves the declaration as the only bound. Rebuild-per-call repeats cheap ancestors. A baseline must pin the worker count because identity can drift under concurrency. The break is acceptable only while there are no users.

Acceptance: the session sequence runs end to end; loading the exported plan and calling `resolve()` reproduces the scope; `override` changes a settable parameter and `reset` restores it; `run()` writes a complete log and reuses no provisional value. No old public entry point remains exported, and the CLI, GUI, and examples use the session.

Selection requires a decision record because the change bumps the plan schema and retires a use-case. Open: whether `FlowSession` belongs in `flow` or `flow_runner`. Without the acceptance sequence, the candidate stays suggested.
