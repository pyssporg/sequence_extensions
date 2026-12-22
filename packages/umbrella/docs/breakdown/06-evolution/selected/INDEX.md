---
title: Selected candidates
summary: Change candidates selected for implementation, recorded ahead of any code change.
---

# Selected candidates

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **IMP-018** [Pickle payload tier for run-log values](pickle-payload-tier-for-run-log-values.md) — Serialize.jsonable falls back to str() for values JSON cannot express; an optional deferred pickle sidecar would preserve full structure
- **IMP-028** [One null rule for parameter values](one-null-rule-for-parameter-values.md) — null is the value None for an optional parameter, missing for a required one, and absence is the only unset signal
- **IMP-056** [Remove duplicated flow state and graph mechanics](remove-duplicated-flow-state-and-graph-mechanics.md) — Flow reimplements futures-owned outcomes, returned-work edges, parameters, policy rules, and graph bookkeeping; consolidate ownership before extending futures
- **IMP-057** [Pin cancellation scope, timing, and audit semantics](pin-cancellation-scope-timing-and-audit-semantics.md) — Use one futures-owned cancellation rule for every execution scope then align flow audit lifecycle and tests
<!-- pb:index:end -->
