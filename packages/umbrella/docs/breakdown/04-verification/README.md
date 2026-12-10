# 04-verification — Verification

How we know it is true: how each claim is checked, the acceptance criteria, and the test strategy and evidence.

## Ask

"How do we know it is true?" — the workspace test strategy and how each claim is verified; per-area maps live in the package breakdowns.

## When to Read

- Before changing a test or a coverage floor.
- When proving that a claim holds.

## Boundary

- Holds the proof only.
- Not the thing under test: its owning layer.
- Not routine build steps: `05-operation/`.
- The engine under test: INFO-011; the product claims: INFO-002.

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with pb-registers. -->
- **INFO-006** [Test strategy](testing.md) — How the workspace suite is run and trusted — workspace config, coverage floor, level markers, the e2e reference gate, and claim verification; per-area detail lives in each package
- **INFO-014** [Stress-hardening findings and dispositions](/packages/flow/docs/breakdown/04-verification/stress-hardening-findings-and-dispositions.md) — Adversarial probes found two hangs, a process-mode wrong-function bug, and determinism/audit holes; every item is fixed or documented with a regression test
- [gui-application](/packages/gui/docs/breakdown/04-verification/gui-application/README.md)
<!-- pb:index:end -->
