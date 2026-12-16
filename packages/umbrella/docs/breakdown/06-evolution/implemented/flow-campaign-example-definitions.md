---
id: IMP-045
type: imp
title: Shared flow campaign graph definitions
summary: The shared prepare and expand node definitions used by the flow examples
date: 2026-12-15
status: implemented
---

# Shared flow campaign graph definitions

## Purpose

The reader verifying the flow examples uses this item to see the shared prepare and expand definitions; without it, repeated examples rebuild the same graph nodes and diverge.

---

Shared flow: `prepare` is cheap; `expand` is marked; `train`/`evaluate` stay unexecuted.

The definitions give every example the same graph: `prepare` produces one case, `expand` fans out over a limit and gathers trained results, `train` and `evaluate` perform the work, and `campaign` and `campaign_auto` submit the root expansion. The marked `expand` node lets inspection resolve only the cheap preparation frontier, while `train` and `evaluate` remain unexecuted until a caller opens them.

The `train`, `evaluate`, `campaign`, and `campaign_auto` definitions are in (Train, evaluate, and campaign entry point definitions) `IMP-051`.

```python
@node(auto_resolve=True)
def prepare(case):
    return {"case": case}


@node
def expand(limit, epochs=3):
    cases = [f"c{i}" for i in range(limit)]
    prepared = [prepare.submit(case) for case in cases]
    trained = [train.submit(item, epochs=epochs) for item in prepared]
    gathered = gather(trained)
    return [evaluate.submit(gathered)]
```
