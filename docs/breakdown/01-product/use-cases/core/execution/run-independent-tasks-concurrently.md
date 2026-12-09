---
id: CP-017
type: capability
title: Run independent tasks concurrently
summary: Independent nodes inside one run execute at the same time; the run returns only once every node has finished
date: 2026-10-14
status: current
---

# Run independent tasks concurrently

## Purpose

The engineer running a campaign of independent simulations uses this capability
to execute them at once; without it, the simulations run in series and the run
can return while work is still running.

---

Six simulations, each a fraction of a second of work, run at once instead of in
series, and the run does not return while any of its work is still running.

**The request** is "run these six independent simulations at once, not in
series."

**The goal** is to keep each simulation independent, none needing another's
result, and to let the run return only when all its work has finished.

**The observable outcome** is that six parallel 0.15 s nodes finish under 0.6 s
while sequential runs need at least 0.9 s; a concurrency limit of one serializes
two 0.1 s nodes to at least 0.2 s; each attempt's record names the worker that
ran it; and the run returns only after every node it launched has finished.

**The evidence** is `tests/flow/test_node.py::test_submit_runs_concurrently`;
`tests/flow/test_run.py::test_max_workers_bounds_concurrency`;
`tests/flow/test_run.py::test_run_drains_pending_nodes_before_returning`;
`tests/flow/test_acceptance.py` — parallelism assertion on the campaign.

**Where it fits.** The limit on concurrent work is
(Bound the concurrency) `CP-021`; dependency ordering is
(Order dependent tasks — general DAG) `CP-018`.

**Where it strains.** How the need is met belongs to
(Shipped surface) `INFO-002` and (Engine design) `INFO-011`.
