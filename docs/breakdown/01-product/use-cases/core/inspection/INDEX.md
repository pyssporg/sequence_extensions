---
title: Core inspection
summary: The library capability for inspecting and resolving a flow before a run
---

# Core inspection

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with pb-registers. -->
- **CP-045** [Inspect a flow before a run](inspect-a-flow-before-a-run.md) — Reachable structure and cheap-node values before spending a run
- **CP-046** [See nodes created inside a node](see-nodes-created-inside-a-node.md) — Inner nodes and their links appear before the expensive nodes run
- **CP-047** [See where the overview is blocked](see-where-the-overview-is-blocked.md) — The unresolved dependency that stops expansion is named, not invented
- **CP-048** [Treat overview values as provisional](treat-overview-values-as-provisional.md) — No run log is written and no value is reused by a later run
- **CP-049** [Declare a node safe to resolve](declare-a-node-safe-to-resolve.md) — The author marks which bodies an overview may execute to reveal children
- **CP-050** [Expand one node on demand](expand-one-node-on-demand.md) — A chosen node resolves and reveals its children without expanding the flow
- **CP-051** [Re-resolve a flow with new parameters](re-resolve-a-flow-with-new-parameters.md) — Fan-out and cheap values update before the expensive run
- **CP-052** [Bound a flow expansion](bound-a-flow-expansion.md) — A wide or deep overview stops at a budget and reports truncation
<!-- pb:index:end -->
