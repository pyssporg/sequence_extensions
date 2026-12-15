# Product breakdown — sequence_extensions

## Purpose

Product-wide current state for the six-distribution workspace under `packages/`: the umbrella `sequence-extensions-flow` and the packages it installs. This is not a package manual; each package owns its own scope, interface, implementation, verification, and operation.

---

## Package map

| Distribution | Package breakdown |
| --- | --- |
| `sequence-extensions-ext` | [`packages/ext`](/packages/ext/docs/breakdown/README.md) |
| `sequence-extensions-futures` | [`packages/futures`](/packages/futures/docs/breakdown/README.md) |
| `sequence-extensions-engine` | [`packages/flow`](/packages/flow/docs/breakdown/README.md) |
| `sequence-extensions-runner` | [`packages/runner`](/packages/runner/docs/breakdown/README.md) |
| `sequence-extensions-gui` | [`packages/gui`](/packages/gui/docs/breakdown/README.md) |
| `sequence-extensions-flow` | [`packages/umbrella`](/packages/umbrella/docs/breakdown/README.md) (this store) |

The five `sequence_extensions` namespace packages share one import root; the GUI is `seq_ext_gui` and depends one way on the engine. Each package's tests sit beside it under `packages/*/tests`, including the flow e2e golden and the umbrella contracts; root `tests/` keeps only the workspace marker policy.

## Layers in this store

- **Intent** — [`INFO-001` vision](00-intent/vision.md): why the workspace exists, its goal, requirements, and success criteria.
- **Product** — [`INFO-010` capability catalog](01-product/use-cases/catalog.md): the cross-package map of use cases. Capability leaves live in the package breakdowns.
- **Architecture** — [`INFO-002` deliverables](02-architecture/deliverables.md) across the six distributions; [`INFO-003` components](02-architecture/components.md) for the cross-package decomposition.
- **Implementation** — [`INFO-005` workspace layout](03-implementation/assets.md): the six-package layout; per-file maps live in each package breakdown.
- **Verification** — [`INFO-006` test strategy](04-verification/testing.md): the workspace test strategy, coverage floor, and claim verification.
- **Operation** — [`INFO-007` install, run, and maintain](05-operation/running.md): workspace install, test, lint, and release steps.
- **Evolution** — [`INFO-013` roadmap](06-evolution/roadmap.md), with candidates in [`selected/`](06-evolution/selected/README.md) and [`suggested/`](06-evolution/suggested/).
- **Review** — [`INFO-045`](07-review/how-a-change-is-reviewed-before-commit.md) pre-commit review and [`INFO-046`](07-review/how-findings-are-classified-and-closed.md) finding closure.
- **History** — the decision archive [`packages/umbrella/docs/archive/archive.zip`](/packages/umbrella/docs/archive/archive.zip), read via `pb archive`, never browsed.

## Boundary

Package scope, interface, implementation, and verification facts live in the package breakdowns. This store owns cross-package intent, the product catalog, cross-package architecture, workspace verification, release, evolution, and review. Per-file maps, test inventories, and install/run detail live in the owning package breakdown. One fact has one home: link the owning package rather than restating it here.
