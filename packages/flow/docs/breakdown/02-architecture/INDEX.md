---
title: Architecture
summary: The flow engine's execution model, node-body contract, plan contract, and internal decomposition
---

# Architecture

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-011** [Flow engine — graph value, executor service, and the run log](flow-engine-decorators-over-the-graph-substrate.md) — Six public names split a mutable FlowGraph from a FlowExecutor run layer over the futures graph substrate; run writes the executed truth
- **INFO-015** [Node body and future consumption](node-body-and-future-consumption.md) — A node body cannot consume a pending future in place — no mid-body await, no .result(), no iteration — so a fan-out list is concrete inside the body and the supported fan-out hands the producer's node to a fan-out node
- **INFO-049** [Flow-plan/3 is the wire contract](flow-plan-3-is-the-wire-contract.md) — Engine owns the flow-plan/3 graph document schema; the plan document is the portable artifact crossing the engine's library border
- **INFO-054** [Engine internal components](engine-internal-components.md) — Private subpackage map of sequence_extensions.flow — configuration, graph/executor, planning, execution helpers, recording, and the packaged plan schema
- **INFO-058** [Flow policy and parameters](flow-policy-and-parameters.md) — Policy precedence field by field, read-only code-bound parameters, and executor keywords that never enter records
- **INFO-059** [Flow run semantics and the run log](flow-run-semantics-and-the-run-log.md) — Cancellation and failure semantics, run-log record kinds, strict serialization, process mode, log reading, and accepted limits
- **INFO-061** [Flow public members and executor operations](flow-public-members-and-executor-operations.md) — Public members of FlowGraph, FlowExecutor, Run, and gather, occurrence metadata access, plus construct, resolve, override, export, and run
- **INFO-062** [Flow run-log reading and accepted limits](flow-run-log-reading-and-accepted-limits.md) — RunLog read, filter, and summarize tools, the absent comparison member, and the accepted limits of threads, gather, process workers, and locks
<!-- pb:index:end -->
