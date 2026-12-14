# Headless — the importable run unit over the core

The headless run API is the minimal importable unit that loads a flow module, selects its root, gates a plan document, and runs it in one call. It consumes the core library and adds no engine capability; like `shell/`, it is an application surface, not part of the core. The shell needs more than one call — selection flags, plan editing, job control — so it is a separate, richer surface.

## How to read this folder

Enter through `INDEX.md`; the leaves state the host-program entry point, discovery of what a module can run, a plan produced without executing a node, and the verdict of a finished unit; the core library contract lives under `/packages/flow/docs/breakdown/01-product/use-cases/README.md`.
