# 00-intent — futures intent

Why `futures` exists, who it serves, and what it refuses to become.

## Ask

"Why does `futures` exist, and what would be lost if it did not?" — the composition and bounded-attempt gaps that `concurrent.futures` leaves to the caller, the two users, the zero-dependency and one-way-import commitments, and the out-of-scope concerns.

## When to Read

- Before proposing a futures change that alters the package's scope.
- When judging whether a request belongs in `futures`, in `ext`, or outside both.

## Boundary

- Holds intent only.
- What a caller must be able to do is `01-product/`.
- How the library is built is `02-architecture/` and `03-implementation/`; the API contract is the [reference](/packages/futures/docs/reference.md).
