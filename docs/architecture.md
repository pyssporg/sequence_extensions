# Architecture

## Purpose

The engineer or agent placing a change uses this document to pick the right
distribution and to see which direction a dependency may point. It owns the
layer order, the one-way dependency rule, and the package boundaries. Package
scope, interfaces, internals, and tests live in the package breakdowns under
`packages/*/docs/breakdown/`; the cross-package decomposition and data flow live
in [`INFO-003`](/packages/umbrella/docs/breakdown/02-architecture/components.md).

---

## Layer order

| Layer | Directory | Distribution | Import root |
| --- | --- | --- | --- |
| 1 | `packages/ext` | `sequence-extensions-ext` | `sequence_extensions.ext` |
| 2 | `packages/futures` | `sequence-extensions-futures` | `sequence_extensions.futures` |
| 3 | `packages/flow` | `sequence-extensions-engine` | `sequence_extensions.flow` |
| 4 | `packages/runner` | `sequence-extensions-runner` | `sequence_extensions.flow_runner` |
| 5 | `packages/gui` | `sequence-extensions-gui` | `seq_ext_gui` |
| 6 | `packages/umbrella` | `sequence-extensions-flow` | `sequence_extensions` |

## One-way rule

A package may import and declare only distributions above it in that table. The
earlier layer is the parent; the later layer is the child.

- A parent never imports a child, declares a dependency on it, or explains
  itself by a child's needs.
- The child owns the mention: it names the parent it builds on, never the other
  way round.
- A package stands alone. Its README and breakdown explain the needs it serves,
  never which sibling consumes it, and never the flow of requirements upward.
- Navigation is not awareness: a parent may link to the cross-package owner or to
  the evidence that records a probe, but it never restates a child's needs as
  its own reason.

The edges that exist today, all pointing from a child to a parent:

- `flow` -> `futures`: imports `sequence_extensions.futures`.
- `runner` -> `flow`: imports `sequence_extensions.flow`.
- `gui` -> `runner` and `flow`: imports `sequence_extensions.flow_runner` and
  `sequence_extensions.flow`; declares both distributions.
- `umbrella` -> all four below it; `gui` arrives only through the `gui` extra.
- `ext` and `futures` import and declare no sibling.

## Why this order

Each package answers a need on its own; the order follows from what each one can
assume about the ones below.

| Package | The need it answers |
| --- | --- |
| `ext` | A general-purpose, dependency-free toolbox for `list`, `dict`, and generator work; useful in any Python project, and this workspace only hosts it |
| `futures` | The futures library: a future can be an input and an output of another future, work can be bounded by a killable child process, and the generic mechanics of waiting, chaining, collecting, and settling arrive ready-made — with policy, run identity, and audit kept out |
| `flow` | One audited run: declared policy, run identity, and one complete log arrive as a single thing, so a campaign stays verifiable after it runs |
| `runner` | A headless run API as the core, with a command line and other frontends as adapters over it |
| `gui` | Non-programmer operation: a campaign owner runs and inspects a flow without writing Python |
| `umbrella` | One install and one import root over the five packages below it |

## Where facts live

- This document: the layer order, the one-way rule, and the boundaries.
- [`INFO-003`](/packages/umbrella/docs/breakdown/02-architecture/components.md):
  cross-package responsibilities, stable interfaces, and data flow.
- The owning package breakdown: scope, interface, internals, tests, operation.
- Root `pyproject.toml`: workspace tooling (pytest, ruff, coverage), not a
  distribution.

## Placing a change

- A change that touches one package's behaviour belongs in that package.
- A change to what crosses a boundary belongs first in the package that owns the
  boundary contract, then in the consumer.
- A change that needs an upward import is rejected: invert the dependency, or
  move the code down to the layer that both sides may reach.
- A cross-package fact stated in a package document is a defect: it belongs
  here or in `INFO-003`, with the package linking to it.

The rule is enforced at review; the test suite carries no automated guard.
