# Intent — ext intent

Why `ext` exists, who it serves, and what it refuses to become. This folder answers "why does `ext` exist, and what would be lost if it did not?" — the sequence-work gap, the two users, the zero-dependency commitment, and the out-of-scope concerns.

## How to read this folder

Read it before proposing a helper that changes the package's scope, or when judging whether a request belongs in `ext`; the layer order that places any other package is owned by `docs/architecture.md`.

This folder holds intent only. What a caller must be able to do is `01-product/`; how the helpers are built is `02-architecture/` and `03-implementation/`; the API contract is `packages/ext/docs/reference.md`.
