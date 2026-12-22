---
id: IMP-057
type: imp
title: Pin cancellation scope, timing, and audit semantics
summary: Implemented futures-owned cancellation, consistent flow verdicts and records, and nonblocking per-graph run exclusion
date: 2026-12-22
status: implemented
---

# Pin cancellation scope, timing, and audit semantics

## Purpose

The maintainer auditing cancellation uses this item to see what changed and which evidence closed it; without it, the implemented behavior and its verification remain scattered across package records.

---

**Before.** Direct execution could emit unbalanced lifecycle observations; evaluation cancellation missed active work and released claims too early. Flow cancelled occurrence futures itself, could contradict its own verdict or report rootless success, and permitted same-graph overlap during finalization or abandoned Python execution.

**Result.** The canonical policy stays at `packages/futures/docs/breakdown/02-architecture/uniform-cancellation-policy.md:18`, with `DR-023` and `DR-024` owning the cross-layer decisions. Futures now owns exact step and evaluation cancellation, start ordering, process termination, and claim retention. Flow delegates its owned evaluation, while `RunSession` owns acceptance, verdict, complete record, and finalization; `Pass` has no cancellation role. Successful runs require a resolved root result.

Each graph now has a nonblocking run exclusion through finalization. Overlap raises `RuntimeError`; separate graphs remain concurrent and sequential rerun is allowed. After a cancelled run returns, abandoned-work claims continue to reject that graph until active Python exits. GUI hard termination and runner job control are unchanged, and `IMP-056` retains separate duplicate-state cleanup.

Old-code regression proofs and focused mapping are dated at `packages/futures/docs/architecture-overhaul-tracker.md:216`. Final gates were 673 engine tests with 93.90% coverage, 145 futures, 318 flow, and 144 GUI tests with one existing StarletteDeprecationWarning; five focused repetitions each passed 41 tests, ruff passed, and `git diff --check` was clean.

Verification was Linux only; non-Linux process behavior is unverified. Abandoned arbitrary Python is not joined, external or user-spawned work remains caller-owned, and no graceful drain or schema/public-surface expansion was added.
