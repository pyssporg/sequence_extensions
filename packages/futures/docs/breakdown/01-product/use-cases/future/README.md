# Future steps — step-level futures capabilities

This folder holds capabilities for working with one step: running it alone and returning its exact result, inspecting its own outcome with a bounded wait, cancelling it, observing its lifecycle, and bounding attempts. Composing steps through future inputs and re-evaluation control belong to `pool/`; inspecting and validating a graph belongs to `graph/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about a step. Inspecting, validating, and diagnosing a graph belongs to `graph/`; composing and evaluating a graph, returned-work resolution, failure handling, cancellation, and re-evaluation control belong to `pool/`. The API contract stays in the futures reference document beside this breakdown.
