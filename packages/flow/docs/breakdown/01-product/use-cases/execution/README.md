# Execution — use cases for the run engine

The execution capabilities: authoring in Python, parallel execution within a chosen budget, DAG ordering, retry and timeout, cancellation, audit, reading what a run did, parameters outside code, embedding, byte-stable reference logs, reusable sub-workflows and nesting, the failure set of a run, and deterministic verification. Each leaf owns one capability a caller relies on.

## How to read this folder

Enter through `INDEX.md`; leaves are ordered by the execution journey, not by call sequence.
