# 02-architecture — flow architecture

The flow engine's design: one node primitive over the futures library, the node-body future contract, the `flow-plan/4` wire contract, and the private subpackages and seams that realize them.

## Ask

"What does the flow engine guarantee, and where does each internal concern live?" — the execution model and run log, the node-body future contract, the plan wire contract, and the subpackage decomposition.

## When to Read

- Before changing a run, a node body's future handling, or the plan document shape.
- Before moving a concern between the private subpackages.

## Boundary

- Holds architecture only.
- Per-symbol signatures are the flow reference at `packages/flow/docs/reference.md`.
- The execution model is Flow engine — graph value, executor service, and the run log `INFO-011`; the node-body contract is Node body and future consumption `INFO-015`; the plan contract is Flow-plan/4 is the only plan wire contract `INFO-049`; the internal decomposition is Engine internal components `INFO-054`; policy and parameters are Flow policy and parameters `INFO-058`; run semantics and the log are Flow run semantics and the run log `INFO-059`.
- Capabilities are `01-product/`; the package's other layers are `03-implementation/` and `04-verification/`; implementation and verification facts are the package breakdown root.
