# Graph relationships — inspecting, validating, and diagnosing a graph

This folder holds capabilities for a graph of steps and their relationships: inspecting a node's reachable graph — its steps in dependency order, roots, connections, and dependents — validating declared dependencies and rejecting cycles, and finding the origin of a failure behind a node that did not run. A step's own direct run and outcome inspection belong to `future/`; composing and evaluating a graph, returned-work resolution, failure handling, cancellation, and re-evaluation control belong to `pool/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about a graph's relationships. The API contract stays in the futures reference document beside this breakdown.
