# 01-product/use-cases — Use Cases

The capability leaves split by delivery surface — `core/` for the library (`CP-016`..`CP-027`, `CP-029`, `CP-030`, `CP-056` execution; `CP-045`, `CP-049`, `CP-051`, `CP-055` inspection; `CP-031`..`CP-035` planning), `shell/` for the standalone `flow-runner` application (`CP-028`), `headless/` for the importable run unit a host program calls (`CP-057`), and `gui/` for the browser (`CP-038`, `CP-062`) — plus the catalog. The browser realization list is `gui/README.md`.

## Ask

"What must a user be able to do, seen from outside?" — the core execution journeys (`CP-016`..`CP-027`, `CP-029`, `CP-030`, `CP-056`, under `core/execution/`), the core inspection journeys (`CP-045`, `CP-049`, `CP-051`, `CP-055`, under `core/inspection/`), the planning journeys (`CP-031`..`CP-035`, under `core/planning/`), the shell application (`CP-028`, under `shell/`), the headless run unit (`CP-057`, under `headless/`), the GUI simple plan view (`CP-038`) and live progress (`CP-062`, under `gui/`), and the catalog at `INFO-010`; the browser realization list is `gui/README.md`.

## When to Read

- Before promising or changing a capability.
- When an integrator asks what must work, for the library, the shell, or the browser.

## Boundary

- Holds needs only.
- Planning journeys (`CP-031`..`CP-035`) are `use-cases/core/planning/`; the delivered design is `02-architecture/`.
- The categories follow the delivery surface: `core/` holds the library contract, `planning/` holds the plan journeys, `shell/` holds the standalone `flow-runner` application, `headless/` holds the minimal importable run unit a host program calls, and `gui/` holds the browser realization list and its capability leaves. The shell, headless, and GUI surfaces consume `core/`; none adds a core capability.
- GUI-wide requirements stay in the parent layer, `01-product/gui-application/` (`REQ-002`).

## How to read this folder

Enter through `INDEX.md`; open `core/` for the library (including `execution/`, `inspection/`, and `planning/`), `shell/` for the standalone application, `headless/` for the importable run unit, and `gui/` for the browser. Each group and subgroup carries its own `README.md` and `INDEX.md`.
