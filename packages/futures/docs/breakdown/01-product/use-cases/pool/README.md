# Pool evaluation — graph-evaluation capabilities

This folder holds capabilities for composing and evaluating a graph: wiring steps through future inputs, scheduling in dependency order within the caller's bound, reusing unchanged work, resolving returned work to its final value, isolating failures and cancelling dependents, controlling re-evaluation through input changes, state clearing, or a forced chain rerun, and cancelling one evaluation's active and pending work. Inspecting and validating the graph belongs to `graph/`; a step's own direct run, outcome inspection, attempt policy, and lifecycle observation belong to `future/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about composing, evaluating, or controlling re-evaluation of a dependency graph. The API contract stays in the futures reference document beside this breakdown.
