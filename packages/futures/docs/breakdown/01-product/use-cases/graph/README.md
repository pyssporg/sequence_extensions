# Graph relationships — composing, inspecting, validating, and navigating a graph

This folder holds capabilities for a graph of steps and their relationships: composing steps whose inputs are other steps' results, inspecting declared and recorded shape, validating and rejecting cycles, traversing and mapping relationships, and finding the failed dependency behind a cancellation. A step's own result belongs to `future/`; evaluation, returned-work resolution, cancellation, and selective re-evaluation belong to `pool/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about a graph's relationships. The API contract stays in the futures reference document beside this breakdown.
