# 05-operation — Operation

How it is run day to day: install, build, test, lint, release, and routine maintenance.

## Ask

"How is it run day to day?" — the install, run, test, lint, and release steps as present in the repo.

## When to Read

- Before installing, running, or releasing.
- When setting up CI or a dev environment.

## Boundary

- Holds routine run steps only.
- Not one-off investigation or design rationale: its owning layer.
- Not accepted design decisions: `02-architecture/`.
- The product it operates: INFO-002.

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with pb-registers. -->
- **INFO-007** [Install, run, and maintain](running.md) — Workspace install, run, test, lint, CI, and release steps; the plan CLI surface is the runner's and the test strategy is INFO-006
- **INFO-012** [Running flows — local and at HPC](/packages/runner/docs/breakdown/05-operation/running-flows-local-and-at-hpc.md) — Operational shape of running a flow — bounded local pool, HPC through the recipe pattern, subprocess timeout layering
- [gui-application](/packages/gui/docs/breakdown/05-operation/gui-application/README.md)
<!-- pb:index:end -->
