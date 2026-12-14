---
title: Selected candidates
summary: Change candidates selected for implementation, recorded ahead of any code change.
---

# Selected candidates

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **IMP-018** [Pickle payload tier for run-log values](pickle-payload-tier-for-run-log-values.md) — jsonable falls back to str() for values JSON cannot express; an optional deferred pickle sidecar would preserve full structure
- **IMP-026** [Reject unknown node parameter names](reject-unknown-node-parameter-names.md) — A parameter name the node signature does not accept fails at injection time instead of reaching the body or being swallowed by **kwargs
- **IMP-028** [One null rule for parameter values](one-null-rule-for-parameter-values.md) — null is the value None for an optional parameter, missing for a required one, and absence is the only unset signal
- **IMP-040** [Separate the flow graph from the executor](separate-the-flow-graph-from-the-executor.md) — A flow graph value, a flow executor service, seven public names, a graph-only plan, cooperative run cancellation, and external comparison
- **IMP-041** [Attest the graph acceptance claims](attest-the-graph-acceptance-claims.md) — Graph-level overlap and bound, the two helper functions, the wrapped-interrupt and identity contracts, and cross-pool rejection, each with a test
<!-- pb:index:end -->
