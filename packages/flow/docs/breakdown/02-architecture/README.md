# 02-architecture — flow architecture

The flow engine's design: one node primitive over the graph substrate, the node-body future contract, the `flow-plan/2` wire contract, and the private subpackages and seams that realize them.

## Ask

"What does the flow engine guarantee, and where does each internal concern live?" — the execution model and run log, the node-body future contract, the plan wire contract, and the subpackage decomposition.

## When to Read

- Before changing a run, a node body's future handling, or the plan document shape.
- Before moving a concern between the private subpackages.

## Boundary

- Holds architecture only.
- Per-symbol signatures are the [flow reference](/packages/flow/docs/reference.md).
- The execution model is [Flow engine](flow-engine-decorators-over-the-graph-substrate.md) `INFO-011`; the node-body contract is [Node body and future consumption](node-body-and-future-consumption.md) `INFO-015`; the plan contract is [Flow-plan/2](flow-plan-2-is-the-wire-contract.md) `INFO-049`; the internal decomposition is [Engine internal components](engine-internal-components.md) `INFO-054`.
- Capabilities are `01-product/`; the package's other layers are [implementation](../03-implementation/README.md) and [verification](../04-verification/README.md); implementation and verification facts are the package [breakdown](../README.md).
