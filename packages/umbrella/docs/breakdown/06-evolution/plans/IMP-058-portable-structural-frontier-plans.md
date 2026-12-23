# Plan: Portable override and exploration plans

## Intent

Rework `IMP-058` under accepted superseding decision `DR-027`: support only the current `flow-plan/4` override-and-exploration document and remove every old-version path. Carry `DR-026`'s operative contract forward while making current code and explicit caller overrides authoritative before every operational use. `DR-025` and `DR-026` remain superseded history.

## Scope

The rework covers engine schema and codec, strict display restore, code synchronization, Resolve and Execute, runner, GUI, examples, fixtures, references, and current-state leaves. Authoritative document content is the selected root and root inputs, explicit parameter, policy, and `auto_resolve` overrides, and which composite occurrences were expanded plus their known relationships. Cached nodes, edges, and effective metadata are view data only. The document stores no outcomes or provisional values.

Strict restore reproduces saved overrides and exploration for display with zero body calls and remains explicitly unvalidated. Before Resolve, Execute, or permitted automatic expansion, code synchronization recomposes necessary composition and applies explicit overrides with code-wins. Cached `read_only`, `reason`, and effective values are never trusted. Remove supplied/propagated provenance and value-equality heuristics; changed code yields stale-identity diagnostics.

Remove every non-current reader, writer, export selector, schema, shim, fixture, example, and CLI/API path. Every non-v4 marker receives a clear unsupported-version error. Only the current document and one current export remain.

Preserve one node primitive, six public flow names, zero runtime dependencies, occurrence identity, the real root and always-active GUI plan, run-log schema and goldens, and current v4 lossless values. `IMP-028` remains independent and unchanged. Historical archive entries remain history. Any exception requires a new superseding decision.

## Steps

Steps 1–5 are complete under `DR-027`, and `RV-001` records the completed implementation review. `IMP-058` remains selected for the real-browser walkthrough and the pre-existing umbrella blocker. Previous structural-restore results are historical evidence only.

1. **Current-only override/exploration schema and strict display restore — complete.** Owner: flow maintainer. Artifacts: current `flow-plan-4.schema.json`, `_internal/planning/schema.py`, `document.py`, `structural.py`, `binding.py`, and current plan tests. Root inputs, explicit overrides, and exploration are authoritative; cached nodes, edges, and effective metadata are view data only. Old-version readers, writers, selectors, schemas, and shims are deleted. Strict display reproduces saved intent with zero body calls, remains unvalidated, rejects outcomes, and rejects every non-v4 marker before composition.

2. **Code synchronization, Resolve, and fresh Execute — complete.** Owner: flow maintainer. Artifacts: `_internal/executor.py`, `_internal/execution/session.py`, and current flow tests. Current code and explicit overrides synchronize before Resolve, Execute, or automatic expansion. Root false gives root-only fresh planning; manual Resolve executes only required prerequisites without a log; Execute recomposes everything with complete logs. Cached metadata and value equality never decide code-wins, and changed code produces stale-identity diagnostics.

3. **Runner deletion, synchronization, and diagnostics — complete.** Owner: runner maintainer. Artifacts: `packages/runner/src/sequence_extensions/flow_runner/headless.py`, `__init__.py`, and current runner tests. Only current v4 gates, selection, CLI/API behavior, and one export remain. Zero-body unvalidated display is distinct from synchronized planning and operations. Explicit overrides survive, stale identities and unsupported versions fail clearly, and post-operation plans are views rather than runtime authority.

4. **GUI current-only exploration and real-root synchronization — complete.** Owner: GUI maintainer. Artifacts: `packages/gui/src/seq_ext_gui/engine.py`, `contracts.py`, `schema.py`, static `app.js`, `plan.js`, `graph.js`, and current GUI tests. Only current v4 validation and import remain. Strict display reproduces saved exploration without bodies or trusting cached metadata. The real root stays active, operations synchronize current code, occurrence identity remains exact, and old markers fail clearly.

5. **Deletion-focused examples, documentation, and fixtures — complete.** Owners: flow, runner, GUI, and umbrella documentation maintainers. Artifacts: package references, `packages/flow/docs/breakdown/02-architecture/flow-plan-4-is-the-wire-contract.md`, runner and GUI contract leaves, umbrella current-state leaves, and wheel schema staging/smoke. Keep only current override/exploration ownership, unvalidated display, code synchronization, stale identity, fresh Execute, and unsupported-version behavior. Remove deleted-artifact references without changing run-log schema or goldens.

6. **Final review and closeout — review complete, closeout remaining.** Owner: workspace maintainer, with each package maintainer reviewing owned artifacts. `RV-001` records no known behavioral defects after final cleanup across engine, runner, GUI, schema, documentation, and resources. It confirms current-only deletion and simplification, unsupported-version tests, unvalidated display, code-wins synchronization, stale identities, prerequisite-limited Resolve, fresh Execute and logs, and GUI saved-versus-synchronized behavior. Keep `IMP-058` selected for the real-browser SVG/focus/pointer walkthrough and the pre-existing umbrella blocker; do not treat either residual as an `IMP-058` behavioral finding.

## Acceptance

- Only current `flow-plan/4` override-and-exploration documents are supported. They authoritatively store selected root and root inputs, explicit caller overrides, and expanded composite occurrences with known relationships. Cached nodes, edges, and effective metadata are view data only; no outcomes or provisional values appear.
- Every non-v4 marker produces a clear unsupported-version error. Only current readers, one current export, schema, fixtures, examples, and CLI/API behavior remain.
- Strict current-document restore reproduces saved overrides and exploration for display with zero node-body calls. Tests and API wording identify it as unvalidated saved exploration, never executable authority.
- Resolve, Execute, and automatic expansion synchronize current code and explicit overrides first. Cached `read_only`, `reason`, and effective values never decide code-wins. Supplied/propagated provenance and value-equality heuristics are absent, and changed code produces stale-identity diagnostics.
- `auto_resolve` remains post-override expansion policy, and root false gives root-only fresh planning. Manual Resolve executes only required prerequisite work without a log. Execute recomposes everything fresh with a complete current log.
- One node primitive, six public flow names, zero runtime dependencies, exact occurrence identity, the real always-active GUI root and plan, run-log schema and goldens, and current v4 lossless values remain unchanged. Deletion and simplification evidence is explicit, and current examples, references, fixtures, and leaves match verified behavior.

## Verification

Final `DR-027` implementation evidence is recorded in `RV-001`: non-GUI workspace 649 passed with 92.60% engine coverage, meeting the 90% target; GUI 164 passed; `ruff check packages tests` passed; `ruff format --check` passed for 59 existing changed Python files; JavaScript checks passed for `app.js`, `plan.js`, `run.js`, and `graph.js`; and `git diff HEAD --check` passed. Only existing changed Python files were format-checked; no full-repository format result is claimed. The v4 schema resource exists and the deleted v3 resource is absent.

Current-only deletion and simplification removed old-version compatibility. Verification covers strict saved display with zero bodies, current-code synchronization and code-wins, stale identities, prerequisite-limited Resolve without a log, fresh Execute with complete run logs, current v4 lossless values, explicit unsupported-version diagnostics, and GUI saved-versus-synchronized behavior. Run-log schema and goldens stay unchanged.

Residual limits remain explicit: no real-browser SVG, focus, or pointer walkthrough was performed, and unsupported dynamic or document structures remain governed by current diagnostics. Umbrella strict validation retains the pre-existing `IMP-028` `_internal/executor.py` HARD and three historical authoring warnings; these are not `IMP-058` findings. Historical counts under superseded decisions, including flow 363, runner 93, and GUI 159, do not verify `DR-027`.

## Stop condition

Stop if any non-v4 marker is accepted or exported, lacks a clear unsupported-version error, or leaves old readers, writers, selectors, schemas, fixtures, examples, or CLI/API behavior behind. Stop if cached nodes, edges, effective metadata, `read_only`, `reason`, or value equality becomes execution authority, or if supplied/propagated provenance or equality heuristics are extended. Stop if outcomes enter the current document, expansion precedes overrides, Resolve executes unnecessary tasks or writes a log, or Execute does not recompose fresh with complete logs. Do not change the preserved public, value, dependency, or run-log boundaries, or edit `IMP-028`. Keep `IMP-058` selected until the real-browser SVG/focus/pointer walkthrough is performed and the pre-existing umbrella blocker is resolved through its owning work; these are closeout conditions, not new `IMP-058` behavioral findings. Any exception requires a superseding decision.
