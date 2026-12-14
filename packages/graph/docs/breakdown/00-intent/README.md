# 00-intent — graph intent

Why `graph` exists, who it serves, and what it refuses to become.

## Ask

"Why does `graph` exist, and what would be lost if it did not?" — the dependency-ordering gap, the two users, the zero-dependency and one-way-import commitments, and the out-of-scope concerns.

## When to Read

- Before proposing a substrate change that alters the package's scope.
- When judging whether a request belongs in `graph`, in `ext`, or outside both.

## Boundary

- Holds intent only.
- What a caller must be able to do is `01-product/`.
- How the substrate is built is `02-architecture/` and `03-implementation/`; the API contract is the [reference](/packages/graph/docs/reference.md).
