# 01-product — ext product

The capabilities a caller needs from the sequence helpers, stated in user-observable terms.

## Ask

"What must a caller be able to do with a sequence?" — chaining transformations, moving between lists and keyed records, and walking a recursive chain with a bound.

## When to Read

- Before promising or changing an `ext` capability.
- When checking that a helper has a real user need behind it.

## Boundary

- Holds the needs only.
- The API contract is the [ext reference](/packages/ext/docs/reference.md).
- How the package is built is `02-architecture/` and `03-implementation/`.
