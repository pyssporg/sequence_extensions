<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->

# Decision Log

Chronological history, newest first. Generated from the flat decision
stream.

| Date | ID | Decision | Layers | Status | Record |
|---|---|---|---|---|---|
| 2026-12-22 | DR-027 | Only current override and exploration plans are supported | architecture, implementation, verification, operation | accepted | `DR-027` |
| 2026-12-22 | DR-026 | Flow plans preserve overrides and exploration, not runtime authority | architecture, implementation, verification, operation | superseded | `DR-026` |
| 2026-12-22 | DR-025 | Structural frontier plans restore structure and execute fresh | architecture, implementation, verification, operation | superseded | `DR-025` |
| 2026-12-22 | DR-024 | Pin cancellation scope, timing, and audit semantics | product, architecture, implementation | accepted | `DR-024` |
| 2026-12-22 | DR-023 | Futures owns future and graph state; flow observes for audit | architecture, implementation | accepted | `DR-023` |
| 2026-12-21 | DR-022 | Flow runs on the futures graph substrate | architecture, implementation | accepted | `DR-022` |
| 2026-11-19 | AD-004 | One headless run API in flow_runner behind both frontends | architecture, implementation | accepted | `AD-004` |
| 2026-11-19 | AD-003 | Ship one distribution with a GUI extra | architecture, implementation | accepted | `AD-003` |
| 2026-11-19 | AD-002 | Merge the GUI into the engine repository | architecture, implementation | accepted | `AD-002` |
| 2026-11-13 | AD-001 | Keep the GUI repo separate and couple through the engine's plan schema | architecture, implementation | accepted | `AD-001` |
| 2026-11-11 | DR-021 | Engine-core size budget with guardrail | intent | accepted | `DR-021` |
| 2026-11-11 | DR-020 | Plan-before-execution via construct-only plan pass | intent, product | accepted | `DR-020` |
| 2026-10-22 | DR-019 | Stress-hardening pass — fail-safe settlement, iterative retries, canonical logs | architecture, implementation, verification | accepted | `DR-019` |
| 2026-10-21 | DR-018 | Compose with nodes, not nested runs | product, architecture, implementation, verification | accepted | `DR-018` |
| 2026-10-21 | DR-017 | One node primitive and explicit runs | product, architecture, implementation, verification | accepted | `DR-017` |
| 2026-10-19 | DR-016 | fixed_clock reference mode — byte-identical run logs for reference storage | product, architecture, implementation, verification | accepted | `DR-016` |
| 2026-10-16 | DR-015 | External configuration and flow-runner — TOML config, per-call resolution, module-scan discovery | product, architecture, implementation, verification, operation | accepted | `DR-015` |
| 2026-10-14 | DR-014 | e2e harness under tests — versioned scratch, pinned run id | verification, implementation | accepted | `DR-014` |
| 2026-10-14 | DR-013 | e2e reference harness — version comparison by RunLog.diff | verification, implementation | accepted | `DR-013` |
| 2026-10-14 | DR-012 | Run-log reading toolkit — filter, summarize, diff | product, architecture, implementation, verification | accepted | `DR-012` |
| 2026-10-14 | DR-011 | Deliverables live in architecture; the product layer is needs only | product, architecture | accepted | `DR-011` |
| 2026-10-14 | DR-010 | Use cases are need statements, not solution descriptions | product, architecture | accepted | `DR-010` |
| 2026-10-14 | DR-009 | Re-author intent and product layers around the shipped direction | intent, product | accepted | `DR-009` |
| 2026-10-14 | DR-008 | ProcessGraphPool — a process-pool executor for CPU-bound tasks | product, architecture, implementation, verification | accepted | `DR-008` |
| 2026-10-14 | DR-007 | Substrate reopen — pool-scoped cancellation and a public bind | architecture, implementation, verification | accepted | `DR-007` |
| 2026-10-14 | DR-006 | Breakdown holds current state only; completed IMPs retire into the archive | operation | accepted | `DR-006` |
| 2026-10-13 | DR-005 | Supersede the workflow layer with an audit-first flow engine | intent, product, architecture, implementation, verification, operation | accepted | `DR-005` |
| 2026-10-11 | DR-004 | By-reference artifact store coupled to the DAG | architecture | superseded | `DR-004` |
| 2026-10-10 | DR-003 | Breakdown restructure: decision archive, references, implemented IMPs | operation, intent | accepted | `DR-003` |
| 2026-10-09 | DR-002 | Lazy tree-walking engine for dynamic adaptation | architecture | superseded | `DR-002` |
| 2026-10-09 | DR-001 | Scoped DAG handle for dynamic adaptation | architecture | superseded | `DR-001` |
