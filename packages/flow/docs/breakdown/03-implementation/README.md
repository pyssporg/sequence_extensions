# 03-implementation — flow implementation

The concrete assets that realize the flow engine: the per-file source map, the packaged schema, and the distribution that carries them. The map records what each module owns, where the tests and docs sit, and which distribution carries them.

## Ask

"With what files and package data is the flow engine built?" — the module roles under `packages/flow/src/sequence_extensions/flow/`, the packaged `flow-plan/2` schema, and the `sequence-extensions-engine` distribution.

## When to Read

- Before adding, moving, or renaming a module in the flow package.
- When checking which artifact ships in the wheel and sdist.

## Boundary

- Holds assets only — the file map, not the design.
- The design they realize is [flow architecture](../02-architecture/README.md); the package front door is [breakdown](../README.md).
- The per-file map is [Which files make up the package](which-files-make-up-the-package.md) `INFO-055`.
