# 01-product/use-cases — Use Cases

The capability leaves split by delivery surface and live in their package stores: `/packages/graph/docs/breakdown/01-product/use-cases/core/` for the dependency-graph substrate (`CP-066`..`CP-069`), `/packages/flow/docs/breakdown/01-product/use-cases/core/` for the library (`CP-016`..`CP-027`, `CP-029`, `CP-030`, `CP-056` execution; `CP-045`, `CP-049`, `CP-051`, `CP-055` inspection; `CP-031`..`CP-035` planning), `/packages/runner/docs/breakdown/01-product/use-cases/shell/` for the standalone `flow-runner` application (`CP-028`), `/packages/runner/docs/breakdown/01-product/use-cases/headless/` for the importable run unit a host program calls (`CP-057`), and `/packages/gui/docs/breakdown/01-product/use-cases/gui/` for the browser (`CP-038`, `CP-062`) — plus the catalog. The browser realization list is `/packages/gui/docs/breakdown/01-product/use-cases/gui/README.md`.

## Ask

"What must a user be able to do, seen from outside?" — the dependency-graph substrate capabilities (`CP-066`..`CP-069`, under `/packages/graph/docs/breakdown/01-product/use-cases/core/`), the core execution journeys (`CP-016`..`CP-027`, `CP-029`, `CP-030`, `CP-056`, under `/packages/flow/docs/breakdown/01-product/use-cases/core/execution/`), the core inspection journeys (`CP-045`, `CP-049`, `CP-051`, `CP-055`, under `/packages/flow/docs/breakdown/01-product/use-cases/core/inspection/`), the planning journeys (`CP-031`..`CP-035`, under `/packages/flow/docs/breakdown/01-product/use-cases/core/planning/`), the shell application (`CP-028`, under `/packages/runner/docs/breakdown/01-product/use-cases/shell/`), the headless run unit (`CP-057`, under `/packages/runner/docs/breakdown/01-product/use-cases/headless/`), the GUI simple plan view (`CP-038`) and live progress (`CP-062`, under `/packages/gui/docs/breakdown/01-product/use-cases/gui/`), and the catalog at `INFO-010`; the browser realization list is `/packages/gui/docs/breakdown/01-product/use-cases/gui/README.md`.

## When to Read

- Before promising or changing a capability.
- When an integrator asks what must work, for the library, the shell, or the browser.

## Boundary

- Holds needs only.
- Planning journeys (`CP-031`..`CP-035`) are `/packages/flow/docs/breakdown/01-product/use-cases/core/planning/`; the delivered design is `02-architecture/`.
- The categories follow the delivery surface: `/packages/graph/docs/breakdown/01-product/use-cases/core/` holds the dependency-graph substrate capabilities, `/packages/flow/docs/breakdown/01-product/use-cases/core/` holds the library contract and plan journeys, `/packages/runner/docs/breakdown/01-product/use-cases/shell/` holds the standalone `flow-runner` application, `/packages/runner/docs/breakdown/01-product/use-cases/headless/` holds the minimal importable run unit a host program calls, and `/packages/gui/docs/breakdown/01-product/use-cases/gui/` holds the browser realization list and its capability leaves. The shell, headless, and GUI surfaces consume the core; none adds a core capability.
- GUI-wide requirements stay in the GUI package, `/packages/gui/docs/breakdown/01-product/gui-application/` (`REQ-002`).

## How to read this folder

Enter through `INDEX.md`; open `/packages/graph/docs/breakdown/01-product/use-cases/core/` for the dependency-graph substrate, `/packages/flow/docs/breakdown/01-product/use-cases/core/` for the library (including `execution/`, `inspection/`, and `planning/`), `/packages/runner/docs/breakdown/01-product/use-cases/shell/` for the standalone application, `/packages/runner/docs/breakdown/01-product/use-cases/headless/` for the importable run unit, and `/packages/gui/docs/breakdown/01-product/use-cases/gui/` for the browser. Each group and subgroup carries its own `README.md` and `INDEX.md`.
