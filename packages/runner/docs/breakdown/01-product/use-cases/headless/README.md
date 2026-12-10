# Headless — the importable run unit over the core

The headless run API is the minimal importable unit that loads a flow module, selects its root, gates a plan document, and runs it in one call. It consumes the core library and adds no engine capability; like `shell/` and `gui/`, it is an application surface, not part of the core. The shell and the browser need more than one call — selection flags, preview, plan editing, job control — so they are separate, richer surfaces.

## How to read this folder

Enter through `INDEX.md`; the one leaf states the host-program entry point, and the core library contract lives under `/packages/flow/docs/breakdown/01-product/use-cases/core/README.md`.
