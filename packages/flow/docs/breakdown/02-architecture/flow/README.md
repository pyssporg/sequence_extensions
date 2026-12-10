# 02-architecture/flow — Flow engine architecture

How the flow engine is organized: the node primitive over the graph substrate, the node-body future contract, the `flow-plan/2` wire contract, and the private subpackages that realize them.

## Ask

"What does each flow architectural leaf own?" — the execution model and run log, the node-body future contract, the plan wire contract, and the subpackage decomposition.

## When to Read

- Before changing a run, a node body's future handling, or the plan document shape.
- Before moving a concern into or out of a private subpackage.

## Boundary

- Holds the flow architecture leaves only.
- The package's other layers are [architecture](../README.md), [implementation](../../03-implementation/README.md), and [verification](../../04-verification/README.md).
- The per-file map is [flow implementation](/packages/flow/docs/breakdown/03-implementation/flow/INDEX.md); execution semantics are [Flow engine](flow-engine-decorators-over-the-graph-substrate.md) `INFO-011`.
