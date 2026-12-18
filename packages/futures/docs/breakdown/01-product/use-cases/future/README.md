# Future steps — step-level futures capabilities

This folder holds capabilities for working with one step as a future: running
it on its own, returning exactly what it produced, waiting for and inspecting
its own result, observing its lifecycle, bounding attempts, changing or
resetting one input, and clearing a step's stored run state to discard its
outcome. A step's own result is exact, including a pending result;
resolving returned work belongs to `pool/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about a step on
its own. Composing steps and graph relationships live in `graph/`; scheduling,
evaluation, reuse, returned-work resolution, cancellation, and selective
re-evaluation live in `pool/`. The package's API contract stays in the futures
reference document beside this breakdown.
