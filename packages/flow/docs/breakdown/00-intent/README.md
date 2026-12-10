# 00-intent — flow intent

Why `flow` exists, who it serves, and what it refuses to become.

## Ask

"Why does `flow` exist, and what would be lost if it did not?" — the policy-and-audit gap above the graph substrate, the two users, the zero-dependency and one-way-import commitments, and the out-of-scope concerns.

## When to Read

- Before proposing an engine change that alters the package's scope.
- When judging whether a request belongs in `flow`, `graph`, `runner`, or the GUI.

## Boundary

- Holds intent only.
- What a caller must be able to do is `01-product/`.
- How the engine is built is `02-architecture/` and `03-implementation/`; the API contract is the [reference](/packages/flow/docs/reference.md).
