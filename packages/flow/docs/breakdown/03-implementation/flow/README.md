# 03-implementation/flow — Flow package implementation

The concrete file map of `sequence_extensions.flow`: what each module owns, where the tests and docs sit, and which distribution carries them.

## Ask

"Which file implements this flow behaviour?" — module roles, the packaged schema, the distribution, and the test and docs locations.

## When to Read

- Before adding, moving, or renaming a flow module.
- When checking whether the schema or another artifact ships with the distribution.

## Boundary

- Holds the asset map only.
- The design is [flow architecture](/packages/flow/docs/breakdown/02-architecture/flow/INDEX.md); the per-file detail is [Which files make up the package](which-files-make-up-the-package.md) `INFO-055`.
- The package front door is [breakdown](../../README.md).
