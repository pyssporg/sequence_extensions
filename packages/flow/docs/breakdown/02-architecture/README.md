# 02-architecture — flow architecture

The flow engine's design: one node primitive over the graph substrate, the node-body future contract, the `flow-plan/2` wire contract, and the private subpackages and seams that realize them.

## Ask

"What does the flow engine guarantee, and where does each internal concern live?" — the execution model, the node-body contract, the plan contract, and the subpackage decomposition.

## When to Read

- Before changing execution semantics, the node-body contract, or the plan contract.
- Before moving a concern between the private subpackages.

## Boundary

- Holds architecture only.
- Per-symbol signatures are the [flow reference](/packages/flow/docs/reference.md).
- The execution model is [Flow engine](flow/flow-engine-decorators-over-the-graph-substrate.md) `INFO-011`; the plan contract is [Flow-plan/2](flow/flow-plan-2-is-the-wire-contract.md) `INFO-049`; the internal decomposition is [Engine internal components](flow/engine-internal-components.md) `INFO-054`.
- Capabilities are `01-product/`; implementation and verification facts are the package [breakdown](../README.md).
