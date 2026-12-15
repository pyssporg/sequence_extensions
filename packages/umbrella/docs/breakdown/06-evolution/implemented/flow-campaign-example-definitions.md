---
id: IMP-045
type: imp
title: Flow campaign example definitions
summary: The shared prepare, expand, train, evaluate, and campaign node definitions used by the flow examples
date: 2026-12-15
status: implemented
---

# Flow campaign example definitions

## Purpose

The reader verifying the flow examples uses this item to see the shared campaign definitions; without it, repeated examples each rebuild the same nodes and diverge.

---

Shared flow: `prepare` is cheap; `expand` is marked; `train`/`evaluate` stay unexecuted.

The definitions give every example the same graph: `prepare` produces one case, `expand` fans out over a limit and gathers trained results, `train` and `evaluate` perform the work, and `campaign` and `campaign_auto` submit the root expansion. The marked `expand` node lets inspection resolve only the cheap preparation frontier, while `train` and `evaluate` remain unexecuted until a caller opens them.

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


@node
def train(prepared, *, epochs=3):
    return fit(prepared, epochs)


@node
def evaluate(trained):
    return score(trained)


@node
def campaign(limit):
    return expand.submit(limit)


@node(auto_resolve=True)
def campaign_auto(limit):
    return expand.submit(limit)
```
