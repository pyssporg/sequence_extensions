# 01-product — futures product

The capabilities a caller needs from the futures library, stated in user-observable terms.

## Ask

"What must a caller be able to do with a future?" — order steps by their dependencies, chain returned work, bound and inspect a result, run a bounded attempt in a child process, keep independent evaluations isolated and acyclic, rely on a shared dependency running once, and decide what a failure does.

## When to Read

- Before promising or changing a `futures` capability.
- When checking that a library feature has a real user need behind it.

## Boundary

- Holds the needs only.
- The API contract is the [futures reference](/packages/futures/docs/reference.md).
- How the library is built is `02-architecture/` and `03-implementation/`.
