# 00-intent — runner intent

This folder holds why `runner` exists, who it serves, and what it refuses to become: the core headless run API, the integrator it serves, the adapters it leaves to their own distributions, and the engine logic it refuses to re-derive.

## How to read this folder

Read these leaves before proposing a runner change that alters the package's scope, or when judging whether a request belongs in `runner`, in `flow`, or in an adapter distribution.

This folder holds intent only: what a caller must be able to do is in `01-product/`; how the run API and CLI are built is summarized in the root README, and the API contract is documented in `reference.md` beside this tree.
