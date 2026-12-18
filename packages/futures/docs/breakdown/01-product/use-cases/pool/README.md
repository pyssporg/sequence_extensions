# Pool evaluation — graph-evaluation capabilities

This folder holds capabilities for evaluating a graph: scheduling steps in
dependency order within the caller's bound, reusing an unchanged evaluation,
resolving returned work to its final value, cancelling only work that depends
on a failure, selectively re-evaluating changed steps and their dependents, and
cancelling an evaluation and its pending work. Composing the graph and its
relationships belong to `graph/`; a step's own result, direct execution,
policy, observation, and mutation belong to `future/`.

## How to read this folder

Enter through `INDEX.md`; each leaf owns one standalone promise about evaluating
a dependency graph. The package's API contract stays in the futures reference
document beside this breakdown.
