# 00-intent — ext intent

Why `ext` exists, who it serves, and what it refuses to become.

## Ask

"Why does `ext` exist, and what would be lost if it did not?" — the sequence-work gap, the two users, the zero-dependency commitment, and the out-of-scope concerns.

## When to Read

- Before proposing a helper that changes the package's scope.
- When judging whether a request belongs in `ext`; the layer order that places
  any other package is owned by [architecture](/docs/architecture.md).

## Boundary

- Holds intent only.
- What a caller must be able to do is `01-product/`.
- How the helpers are built is `02-architecture/` and `03-implementation/`; the API contract is the [reference](/packages/ext/docs/reference.md).
