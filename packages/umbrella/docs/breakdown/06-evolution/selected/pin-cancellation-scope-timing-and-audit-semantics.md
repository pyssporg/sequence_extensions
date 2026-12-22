---
id: IMP-057
type: imp
title: Pin cancellation scope, timing, and audit semantics
summary: Use one futures-owned cancellation rule for every execution scope then align flow audit lifecycle and tests
date: 2026-12-22
status: selected
---

# Pin cancellation scope, timing, and audit semantics

## Purpose

The maintainer changing cancellation uses this item to align every execution scope with one futures-owned policy; without it, each layer can redefine cancellation and recreate races, unsafe overlap, and incomplete records.

---

Cancellation has one rule, and scope changes only blast radius. The canonical policy lives at `packages/futures/docs/breakdown/02-architecture/uniform-cancellation-policy.md:18`; other packages reference it and add only their own run or application promises. `DR-024` records the cross-layer semantics. This item closes implementation gaps without adding graceful drain or a second execution model.

- Direct execution can emit a start observation after pre-start cancellation has already finished the lifecycle, leaving a start without settlement (`packages/futures/src/sequence_extensions/futures/recursive_future.py:407-419`, `packages/futures/src/sequence_extensions/futures/_internal/state.py:181-198`). Start and cancellation need one atomic order.
- Evaluation currently cancels only pending entries and can return before a claimed worker enters the body (`packages/futures/src/sequence_extensions/futures/_internal/evaluation.py:250-263`, `packages/futures/src/sequence_extensions/futures/_internal/evaluation.py:319-343`). It must cancel exact active and pending entries under the same policy.
- Evaluation entries retain their own raw outcome, generation, and execution, while public node state exposes only the latest execution (`packages/futures/src/sequence_extensions/futures/_internal/evaluation.py:16-35`, `packages/futures/src/sequence_extensions/futures/_internal/state.py:17-24`). Cancellation must use entry state so overlapping direct runs and other evaluations survive.
- Logical resolution currently releases claims that can still have abandoned bodies executing (`packages/futures/src/sequence_extensions/futures/_internal/evaluation.py:355-374`). Outcome delivery and physical claim release must separate.
- Flow can record successful task rows and then return a cancelled verdict because finalization reads the raw event independently of the watcher (`packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:262-280`, `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:338-347`). Cancellation and completion need one winner.
- Submission to a closed supplied pool can produce a successful run with no root result (`packages/futures/src/sequence_extensions/futures/recursive_pool.py:101-105`, `packages/flow/src/sequence_extensions/flow/_internal/execution/session.py:257-280`). Success requires a resolved root result.
- Immediate same-graph rerun can overlap an abandoned Python thread because the pass clears persistent futures (`packages/flow/src/sequence_extensions/flow/_internal/execution/pass_engine.py:67-74`). Rerun must be rejected until abandoned work exits.

Futures owns start order, exact step and evaluation cancellation, active process termination, and claim retention. Flow owns run cancellation acceptance, verdict, complete record, and rerun exclusion; its occurrence-level cancellation fan-out is deleted after futures proves equivalent scope coverage. GUI hard termination remains separate with an intentionally incomplete record. Operating-system signal translation remains host-owned; runner job control does not change.

- Done when: one policy covers pending and active work in every scope; evaluation cancellation isolates exact entries and returned futures work; overlapping direct runs and other evaluations survive; claims remain until abandoned bodies exit; flow has no occurrence-level cancellation fan-out; active process termination and reaping are proven at flow level; lifecycle observations balance; a rootless run never reports success; verdicts cannot contradict; same-graph rerun cannot overlap abandoned work; GUI behavior remains unchanged; public references match implementation.
- Depends on: the ownership boundary in `DR-023` and uniform cancellation contract in `DR-024`; `IMP-056` retains other duplicate-state removal while this item owns cancellation behavior.
- Next: implement the shared futures start and exact-entry cancellation paths, then remove flow fan-out and fix verdict and rerun safety using the ordered plan.
