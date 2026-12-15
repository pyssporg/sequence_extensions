# Product breakdown — sequence_extensions

Product-wide current state for the six-distribution workspace under `packages/`: the umbrella `sequence-extensions-flow` and the packages it installs. This is not a package manual; each package owns its own scope, interface, implementation, verification, and operation.

The package map runs from `packages/ext` through `packages/futures`, `packages/flow`, `packages/runner`, and `packages/gui` to the umbrella `packages/umbrella` (this store). The five `sequence_extensions` namespace packages share one import root; the GUI is `seq_ext_gui` and depends one way on the engine. Each package's tests sit beside it under `packages/*/tests`, including the flow e2e golden and the umbrella contracts; root `tests/` keeps only the workspace marker policy.

Package scope, interface, implementation, and verification facts live in the package breakdowns. This store owns cross-package intent, the product catalog, cross-package architecture, workspace verification, release, evolution, and review. Per-file maps, test inventories, and install/run detail live in the owning package breakdown. One fact has one home: link the owning package rather than restating it here.

History lives in `packages/umbrella/docs/archive/archive.zip`, reached with `bdf archive list`, `bdf archive read <REF>`, and `bdf archive add <FILE>`, never browsed; live leaves never cite a record.

## How to read this folder

Enter through this folder's `INDEX.md` — its generated `## Contents` lists the direct children with one-line summaries — then open the folder for the layer or concern you need. The layers follow the breakdown model: intent, product, architecture, implementation, verification, operation, evolution (work), and review.
