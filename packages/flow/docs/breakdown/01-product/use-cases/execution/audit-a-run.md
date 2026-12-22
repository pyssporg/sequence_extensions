---
id: CP-020
type: capability
title: Audit a run
summary: Every run leaves one complete, ordered record — each attempt, each skip, the run's verdict, each executed attempt's effective policy, stable occurrence identity, and optional payload sidecars, readable with plain tools
date: 2026-10-14
status: current
---

# Audit a run

## Purpose

The engineer defending a run's verdict uses this capability to keep one complete ordered record
of every attempt and skip; without it, the verdict cannot name what failed or produced what.

---

One complete ordered record makes a run's verdict defensible: it names which case ran, which failed on which attempt, what value each produced, and when. Success requires a resolved root result; a rootless run reports an error unless cancellation was accepted under (Cancel a run) `CP-056`. The record outlives the run and is complete the moment the campaign returns.

Each submitted occurrence has a distinct stable identity across repetitions, retries, and out-of-order completion; parent context is part of it, and each result or failure is attributed to the occurrence the engine submitted rather than to the caller's payload. Identity stays stable in reference storage. Each executed attempt records the policy it actually ran under: retry count, pause, time limit, and whether it captured its payload; a skipped step records no executed policy. When payload capture is enabled, each executed attempt also references a plain JSON sidecar file beside the log holding its projected inputs and result or error; the sidecar serves documentation and debugging, not replay input or a long-term artifact store, and non-JSON values are not preserved exactly.

**The request** is "prove what happened in this run, including which repeated submission produced each result."

**The goal** is one complete, ordered, readable record of every attempt, skip, verdict, effective policy, occurrence identity, and optional payload sidecar that outlives the run.

**The observable outcome** is that the record is complete the moment the run returns and can be read later with ordinary tools, one entry per line, greppable and diffable. Each case's attempts are numbered in order, a failed attempt appears before the successful retry, a step whose dependency failed gets exactly one record marking it skipped, and the run's verdict names the failure. A failed run still leaves the records it produced and explains the failure without re-running it.

1. The record is complete when the run returns: every attempt, every skip, and the run's verdict are present in order; a case's attempts are numbered in order, with a failed attempt recorded before the successful retry. Success requires a resolved root result, and a rootless run without accepted cancellation reports an error, never success.
2. A step whose dependency failed never starts and gets exactly one record marking it skipped; a failed run still leaves the records it produced and explains the failure, and replay is out of scope.
3. Each submitted occurrence has one distinct stable identity with parent context across repeats, retries, and out-of-order completion; results and failures belong to that engine-submitted occurrence, not the caller's payload, and identity stays stable in reference storage.
4. Each executed attempt records the effective retry count, pause, time limit, and payload-capture switch; a skipped step records no executed policy.
5. The record is plain text, one entry per line, readable, greppable, and diffable with ordinary tools; when payload capture is enabled, an executed attempt references a plain JSON sidecar file beside the log, while non-JSON values are not exact and the sidecar is neither replay input nor an artifact store.

**Where it fits.** The retry behavior that produces the attempts is (Retry, back off, and bound a task) `CP-019`; the record's failure list is (Read the failure set of a run) `CP-079`; enabling payload capture outside the code is (Set a flow's parameters outside the code) `CP-026`.

**Where it strains.** Payload sidecars use the log's JSON projection, so non-JSON values are not preserved exactly. Replay by re-execution is out of scope: the record proves what ran, and a re-run is a fresh run. A skipped step carries no executed policy, and occurrence identity names the engine-submitted occurrence, not the caller's payload.
