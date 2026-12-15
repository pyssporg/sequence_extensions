# 02-architecture — Architecture

This folder holds what is delivered and how it is organized: the public surface, component decomposition, data and message flow, interfaces, and structural decisions. It answers "What is delivered, and how is it organized?" across the six distributions and their interface contracts.

The folder holds the organizing design only, not specific files or scripts (implementation), not the proof strategy (verification), and not current package internals (the package breakdowns). Library borders carry standard artifacts first; public API types are the only fallback, and internal objects never cross.

## How to read this folder

Enter through `INDEX.md`; read the deliverables leaf for what ships and the components leaf for the cross-package decomposition. Read before adding or changing a component, the public surface, or an interface.
