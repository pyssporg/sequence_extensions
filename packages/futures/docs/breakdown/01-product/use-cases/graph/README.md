# Graph relationships — inspecting, validating, and navigating a graph

This folder holds capabilities for a graph of steps and their relationships: inspecting declared and recorded shape and relationships, and validating and rejecting cycles. A step's own result and passing a future as an input belong to `future/`; evaluation, returned-work resolution, failure handling, cancellation, and selective re-evaluation belong to `pool/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about a graph's relationships. The API contract stays in the futures reference document beside this breakdown.
