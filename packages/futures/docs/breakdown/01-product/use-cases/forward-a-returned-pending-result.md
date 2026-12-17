---
id: CP-078
type: capability
title: Forward a returned pending result
summary: A step that returns another pending result has that result forwarded as its own without a worker awaiting twice; a returned plain Future is joined without blocking, though its return path has no dedicated test
date: 2026-12-15
status: current
---

# Forward a returned pending result

## Purpose

The engineer whose step finishes by returning another pending result uses this capability to have the outer step yield that result without a worker waiting twice; without it, the returned work is awaited again or blocks a worker.

---

The same expectation applies when a step finishes by returning another pending result: that result is forwarded as the step's own instead of being awaited a second time by a worker.

**The request** is "let a step hand back another pending result and give me that value as its result without waiting twice."

**The goal** is a returned pending result forwarded as the step's result rather than awaited again.

**The observable outcome** is that a step that returns another graph node yields the inner value as its own, and a returned plain future is joined without a worker blocking on it.

1. A step that returns another graph node yields the inner value through the outer result.
2. A step that returns a plain future yields that value too, with no worker waiting on the handoff.

**The evidence** for forwarding a returned graph node is `packages/futures/tests/test_graph_future.py:80` (`test_nested_future_multinested`) and `:89` (`test_nested_future_multinested_2`). The mechanism is `packages/futures/src/sequence_extensions/futures/_internal/node.py:240`..`:248` (a returned `GraphFuture` or plain `Future` is chained; no worker waits). The plain-`Future` return path at `_internal/node.py:245` has no dedicated test; the only tested plain future is an input, at `packages/futures/tests/test_contracts.py:157` (`test_is_dependency_predicate`) and `packages/futures/examples/graph_futures.py:49`, run by `packages/futures/tests/test_examples.py:24` (`test_graph_futures_plain_future_dependency`).

**Where it fits.** A step that hands back another graph node is (Chain a returned future) `CP-067`; the shared-result expectation is (Rely on one shared dependency) `CP-075`; reading the forwarded value is (Bound and inspect a result) `CP-068`.

**Where it strains.** Forwarding carries only the value; the returned work's policy and record stay with its owner. The plain-`Future` return path is implemented but untested on its own.
