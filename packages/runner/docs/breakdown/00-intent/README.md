# 00-intent — runner intent

## Purpose

Why `runner` exists, who it serves, and what it refuses to become.

## Ask

"Why does `runner` exist, and what would be lost if it did not?" — the core headless run API, the integrator it serves, the adapters it leaves to their own distributions, and the engine logic it refuses to re-derive.

## When to Read

- Before proposing a runner change that alters the package's scope.
- When judging whether a request belongs in `runner`, in `flow`, or in an adapter distribution.

## Boundary

- Holds intent only.
- What a caller must be able to do is `01-product/`.
- How the run API and CLI are built is `02-architecture/` and `03-implementation/`; the API contract is the [reference](/packages/runner/docs/reference.md).
