# 01-product — GUI Product Requirements

The single GUI requirement, plus the [use cases](use-cases/INDEX.md) the browser realizes.

## Ask

"What must the GUI guarantee the user observes?" — the tool works locally and offline with no network access (`REQ-002`). The operator journey that watches a run lives in `/packages/gui/docs/breakdown/01-product/use-cases/` (`CP-062`); the edit-trust and preview guarantees are folded into `CP-033` and `CP-031`.

## When to Read

- Before promising or changing a GUI behaviour.
- When deciding whether a limitation needs a visible warning.

## Boundary

- Holds `REQ-002` only.
- The user-facing journeys are `/packages/gui/docs/breakdown/01-product/use-cases/`; the design that satisfies them is `/packages/gui/docs/breakdown/02-architecture/`.
- Engine-wide needs stay in the parent layer, `/packages/flow/docs/breakdown/01-product/use-cases/` (`CP-016`..`CP-027`, `CP-029`, `CP-030`, `CP-056`).
