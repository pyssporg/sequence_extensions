# 01-product — graph product

The capabilities a caller needs from the dependency-graph substrate, stated in user-observable terms.

## Ask

"What must a caller be able to do with a dependency graph?" — order steps by their dependencies, chain returned work, bound and inspect a result, and keep independent evaluations isolated and acyclic.

## When to Read

- Before promising or changing a `graph` capability.
- When checking that a substrate feature has a real user need behind it.

## Boundary

- Holds the needs only.
- The API contract is the [graph reference](/packages/graph/docs/reference.md).
- How the substrate is built is `02-architecture/` and `03-implementation/`.
