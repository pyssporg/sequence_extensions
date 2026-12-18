# Graph relationships — composing, inspecting, validating, and navigating a graph

This folder holds capabilities for working with a graph of steps and their
relationships: composing steps whose inputs are other steps' results,
inspecting declared and recorded shape and connections, validating a graph and
rejecting cycles, traversing and mapping relationships, and finding the failed
dependency behind a cancellation. A step's own result belongs to `future/`;
scheduling, evaluation, reuse, returned-work resolution, cancellation, and
selective re-evaluation belong to `pool/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about a graph's
relationships. The package's API contract stays in the futures reference
document beside this breakdown.
