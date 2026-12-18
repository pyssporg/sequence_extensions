# Future steps — step-level futures capabilities

This folder holds capabilities for working with one step: running it alone and returning its exact result, waiting for and inspecting its own result, observing its lifecycle, bounding attempts, passing another step's future as an input, overwriting one input, and clearing its stored run state. Resolving returned work belongs to `pool/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about a step. Iterating over, retrieving, inspecting, and validating a graph belongs to `graph/`; scheduling, evaluation, reuse, returned-work resolution, failure handling, cancellation, and selective re-evaluation belong to `pool/`. The API contract stays in the futures reference document beside this breakdown.
