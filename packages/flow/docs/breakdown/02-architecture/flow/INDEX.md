---
title: Flow engine
summary: The execution model, node-body contract, plan contract, and internal components of sequence_extensions.flow
---

# Flow engine

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-011** [Flow engine — one node primitive over the graph substrate](flow-engine-decorators-over-the-graph-substrate.md) — The flow layer wraps plain functions with @node policy; execute_flow opens a run; futures as arguments are dependency edges; the run log is the executed truth of a run
- **INFO-015** [Node body and future consumption](node-body-and-future-consumption.md) — A node body cannot consume a pending future in place — no mid-body await, no .result(), no iteration — so a fan-out list is concrete inside the body and the supported fan-out hands the producer's future to a fan-out node
- **INFO-049** [Flow-plan/2 is the wire contract](flow-plan-2-is-the-wire-contract.md) — Engine owns the schema; the only contract between the engine and GUI import packages, validated by the GUI
- **INFO-054** [Engine internal components](engine-internal-components.md) — Private subpackage map of sequence_extensions.flow — configuration, planning, execution, recording, and the packaged plan schema
<!-- pb:index:end -->
