# 06-evolution — Evolution

What might change, and why.

Holds change records:
- Undecided IMPs (evidence-backed pain or risk) in `suggested/`.
- Selected-but-not-yet-implemented work in `selected/`.
- Implemented IMP records in `implemented/`.

## Ask

"What might change, and why?" — the open improvement candidates, the work selected for implementation, and the implemented records.

## How ideas flow

Idea to IMP to decision to task, per the change pipeline:

- **Idea** — a pain or risk, with evidence.
- **IMP** — a scoped candidate, filed under `selected/`. Not yet decided.
- **Decision record** — required when the change alters the accepted baseline or spans layers. Filed via `pb archive add` into `packages/umbrella/docs/archive/archive.zip`.
- **Task** — concrete work from the accepted IMP or decision. Only tasks produce code changes.
- **Implement and verify** — the owning layer adopts the state.
- **Retire** — the completed IMP leaves the tree, archived via `pb archive add --deprecated`. The tree holds current state and open candidates only (`DR-006`).

## Boundary

- Holds open candidates for change and implemented IMP records.
- Never restates current state.
- Never holds accepted decisions (those live in the owning leaf and the archive `packages/umbrella/docs/archive/archive.zip`).

## Open IMPs

The open IMPs are the files in `suggested/` and `selected/`; each IMP's `status:` is the tracker. Implemented IMPs sit in `implemented/` and are no longer tracked. Working plans for selected IMPs live in `plans/`; enter through `plans/INDEX.md`.

Direction pointers: `INFO-013`.

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with pb-registers. -->
- **INFO-013** [Roadmap](roadmap.md) — Direction pointers for the flow engine — parallelism local and at HPC, determinism and audit, engine hygiene; rows cite canonical homes by ID
- [selected](selected/README.md)
<!-- pb:index:end -->
