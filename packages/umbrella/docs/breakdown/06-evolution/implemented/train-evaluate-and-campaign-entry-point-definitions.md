---
id: IMP-051
type: imp
title: Train, evaluate, and campaign entry point definitions
summary: The train, evaluate, campaign, and campaign_auto node definitions used by the flow examples
date: 2026-12-15
status: implemented
---

# Train, evaluate, and campaign entry point definitions

## Purpose

The reader verifying the flow examples uses this item to see the train, evaluate, and campaign entry definitions; without it, those shared work and entry nodes are missing from the example set.

---

The work definitions and campaign entry points complete the shared graph from (Shared flow campaign graph definitions) `IMP-045`. `train` calls `fit(prepared, epochs)`, `evaluate` calls `score(trained)`, and both stay unexecuted until a caller opens them. `campaign` and `campaign_auto` submit the root expansion by returning `expand.submit(limit)`; `campaign` is a plain `@node`, while `campaign_auto` is marked `@node(auto_resolve=True)` so inspection can resolve the marked frontier. All four functions carry their own `@node` decorators.

```python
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
