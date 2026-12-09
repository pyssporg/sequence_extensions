# 01-product/use-cases — Use Cases

The capability leaves — execution use cases `CP-016`..`CP-030` under `core/execution/`, inspection use cases `CP-045`, `CP-049`, `CP-051`, and `CP-055` under `core/inspection/`, workflow journeys `CP-036`..`CP-044` under `gui/workflow/`, and graph interactions `CP-053` under `gui/graph/` — plus the catalog that groups them.

## Ask

"What must a user be able to do, seen from outside?" — the execution journeys (`CP-016`..`CP-030`, under `core/execution/`), the inspection journeys (`CP-045`, `CP-049`, `CP-051`, `CP-055`, under `core/inspection/`), the workflow journeys (`CP-036`..`CP-044`, under `gui/workflow/`, and `CP-053` under `gui/graph/`), and the catalog at `INFO-010`.

## When to Read

- Before promising or changing a capability.
- When an integrator asks what must work, for the library or for the browser.

## Boundary

- Holds needs only.
- Planning-only journeys (`CP-031`..`CP-035`) are `01-product/planning/`; the delivered design is `02-architecture/`.
- The library/GUI split is `core/` and `gui/`; each holds its execution or workflow leaves and an inspection or graph subfolder for the deeper-graph capability.
- GUI-wide requirements stay in the parent layer, `01-product/gui-application/` (`REQ-001`..`REQ-004`).

## How to read this folder

Enter through `INDEX.md`; open `core/` for the library and `gui/` for the browser. Each group and subgroup carries its own `README.md` and `INDEX.md`.
