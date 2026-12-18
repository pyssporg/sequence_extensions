# Pool evaluation — graph-evaluation capabilities

This folder holds capabilities for evaluating a graph: scheduling in dependency order within the caller's bound, reusing unchanged work, resolving returned work to its final value, cancelling only work that depends on a failure and identifying the failure behind a cancellation, selective re-evaluation, forcing a full chain re-run, and cancelling an evaluation and its pending work. Iterating over, retrieving, inspecting, and validating the graph belongs to `graph/`; a step's own result, direct execution, policy, observation, and mutation belong to `future/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about evaluating a dependency graph. The API contract stays in the futures reference document beside this breakdown.
