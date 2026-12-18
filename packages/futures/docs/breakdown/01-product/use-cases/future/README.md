# Future steps — step-level futures capabilities

This folder holds capabilities for working with one step: running it alone, returning exactly what it produced, waiting for and inspecting its own result, observing its lifecycle, bounding attempts, changing or resetting one input, and clearing its stored run state. A step's own result is exact, including a pending result; resolving returned work belongs to `pool/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about a step. Composing steps belongs to `graph/`; scheduling, evaluation, reuse, returned-work resolution, cancellation, and selective re-evaluation belong to `pool/`. The API contract stays in the futures reference document beside this breakdown.
