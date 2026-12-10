# 04-verification — flow verification

The evidence that the flow engine and its subpackages behave as the architecture and product layers claim: which test file proves which concern, the current suite snapshot, and the stress-hardening record.

## Ask

"What proves a flow change, and where is the evidence?" — the suite map and snapshot, the test file per concern, the stress regressions, and the workspace-level checks that stay outside this package.

## When to Read

- Before claiming a flow change is verified.
- When deciding where a new regression test belongs.

## Boundary

- Holds verification only.
- The test files themselves live in `packages/flow/tests/`.
- Execution semantics are `02-architecture/flow/`; the suite map is [How the flow suite is organised](how-the-flow-suite-is-organised.md) `TEST-005`, and the hardening record is [Stress-hardening findings and dispositions](stress-hardening-findings-and-dispositions.md) `INFO-014`.
