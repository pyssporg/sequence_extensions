# 02-architecture — Architecture

What is delivered and how it is organized: the public surface, component decomposition, data and message flow, interfaces, and structural decisions.

## Ask

"What is delivered, and how is it organized?" — the six distributions, the public surface, the data flow, and the interface contracts.

## When to Read

- Before adding or changing a component, the public surface, or an interface.
- When tracing how a value flows from input to output.

## Boundary

- Holds the organizing design only.
- Not specific files or scripts: `03-implementation/`.
- Not the proof strategy: `04-verification/`.
- The flow engine's execution model: INFO-011.
- Library borders carry standard artifacts first; public API types are the only
  fallback, and internal objects never cross.

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with pb-registers. -->
- **INFO-002** [Deliverables](deliverables.md) — What sequence_extensions ships — six distributions, their import roots, one-line responsibilities, and explicit out-of-scope items
- **INFO-003** [Components](components.md) — Cross-package decomposition of the five import packages — responsibilities, dependency order, data flow, and package-level interfaces; engine internals live in the package breakdowns
- **INFO-011** [Flow engine — one node primitive over the graph substrate](/packages/flow/docs/breakdown/02-architecture/flow/flow-engine-decorators-over-the-graph-substrate.md) — The flow layer wraps plain functions with @node policy; execute_flow opens a run; futures as arguments are dependency edges; the run log is the executed truth of a run
- **INFO-015** [Node body and future consumption](/packages/flow/docs/breakdown/02-architecture/flow/node-body-and-future-consumption.md) — A node body cannot consume a pending future in place — no mid-body await, no .result(), no iteration — so a fan-out list is concrete inside the body and the supported fan-out hands the producer's future to a fan-out node
- **INFO-049** [Flow-plan/2 is the wire contract](/packages/flow/docs/breakdown/02-architecture/flow/flow-plan-2-is-the-wire-contract.md) — Engine owns the schema; the only contract between the engine and GUI import packages, validated by the GUI
- [flow](/packages/flow/docs/breakdown/02-architecture/flow/README.md)
- [gui-application](/packages/gui/docs/breakdown/02-architecture/gui-application/README.md)
<!-- pb:index:end -->
