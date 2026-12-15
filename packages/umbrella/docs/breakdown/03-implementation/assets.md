---
id: INFO-005
type: info
title: Workspace layout
summary: How the six-package workspace is laid out — distributions, source trees, tests, examples, and root tooling; per-file maps live in each package breakdown
date: 2026-11-13
status: current
---

# Workspace layout

## Purpose

The engineer adding a package, a test tree, or a workspace tool uses this node to see the monorepo layout and where each kind of file belongs; without it, workspace-level structure is indistinguishable from package-level file maps.

---

The workspace is six distributions under `packages/`, each owning its own `pyproject.toml`, source tree, docs, and tests beside it. The five `sequence_extensions` namespace packages share one import root; the GUI is `seq_ext_gui`. Python >= 3.11, MIT; the engine distributions have zero runtime dependencies, and the GUI's third-party dependencies arrive only through the umbrella's `gui` extra.

## Layout

| Location | Owns |
| --- | --- |
| `pyproject.toml` | Workspace tooling: pytest, coverage, markers, ruff; no distribution |
| `packages/<pkg>/pyproject.toml:1` | Build metadata, version, console scripts |
| `packages/<pkg>/src/` | The package source tree |
| `packages/<pkg>/tests/` | Tests beside the package they exercise |
| `packages/<pkg>/docs/breakdown/` | The package breakdown that owns its file and symbol map |
| `packages/<pkg>/examples/` | Runnable tours, each beside the package that owns it |

The exact per-file map, entry points, and key config are package facts: the GUI in its implementation layer, `flow` in its implementation layer, and `ext`, `futures`, and `runner` in their package breakdowns. This node owns only the cross-package layout.

Component design is `INFO-003`; engine design lives in the flow package's architecture layer.
