# Product — ext product

The capabilities a caller needs from the sequence helpers, stated in user-observable terms. It answers "what must a caller be able to do with a sequence?" — chaining transformations, moving between lists and keyed records, walking a recursive chain with a bound, asking predicate and membership questions, combining two result lists, merging and inverting keyed maps, aggregating to one summary, and rendering or coercing values for a report.

## How to read this folder

Read it before promising or changing an `ext` capability, or when checking that a helper has a real user need behind it.

This folder holds the needs only. The API contract is `packages/ext/docs/reference.md`; how the package is built is `02-architecture/` and `03-implementation/`.
