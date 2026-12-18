# Execution — use cases for the run engine

The execution capabilities: authoring in Python, concurrency and its bound, run cancellation, DAG ordering, retry and timeout, audit, reading what a run did, exporting a run's arguments and outputs for documentation and debugging, parameters outside code, embedding, byte-stable and reproducible logs, composite and reusable sub-workflows, occurrence identity, effective policy, the failure set of a run, and deterministic comparison of two runs. Each leaf owns one capability a caller relies on.

## How to read this folder

Enter through `INDEX.md`; leaves are ordered by the execution journey, not by call sequence.
