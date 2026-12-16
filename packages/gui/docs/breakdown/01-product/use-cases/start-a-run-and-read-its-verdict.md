---
id: CP-085
type: capability
title: Start a run and read its verdict
summary: Start a run and read status, duration, result, and log in the browser
date: 2026-12-14
status: current
---

# Start a run and read its verdict

## Purpose

The operator who has prepared a plan uses this capability to start the run and read its verdict in the browser, so success, duration, result, and log are known without a terminal; without it, the run is unobservable.

---

The operator presses Execute on an evaluated plan. The browser starts one job, follows that job's event stream, and finishes with a verdict strip that names what happened and where the run log is.

**The request** is "run this plan and tell me how it went."

**The goal** is to start one job and end with a readable verdict rather than a terminal session.

**The observable outcome** is that Execute returns a job, the page follows its events, the job ends in a terminal state, and the strip reports the run's status, result, duration, and log path; a failure also names the error and failed steps.

1. Execute starts one job and returns its id, and the page subscribes to that job's events.
2. The job reports a terminal state and the stream ends with a done event.
3. The verdict strip reports the run's status, result, duration, and log path.
4. A failed run reports its error and failed step paths; a succeeded run reports its result.

**The evidence** is `packages/gui/tests/test_api.py:194-226`, which proves an execute returns a job id, a terminal status, ordered status/log/done events, and replay; and `packages/gui/tests/test_jobs.py:42-67`, which proves the succeeded status, result, exit code, and that the job directory holds `request.json`, `result.json`, and `stderr.log` while its `log_dir` holds a `.jsonl` log. `packages/gui/tests/test_engine.py:385-410` proves `run.log` sits under the run's log directory, and `:412-439` proves a failure carries failed nodes. The verdict strip (`app.js:1439-1488`) and its status, duration, result, and log fields are not exercised by a browser test; only the source and the server payload are.

**Where it fits.** It follows (Set a run's inputs in the browser) `CP-084` and (Tune per-node policy for one run) `CP-086`, and it executes the plan (See the plan as a simple graph) `CP-038` presents. Live progress during the run is (Watch a run while it runs) `CP-062`, and stopping it early is (Cancel a running job) `CP-087`.

**Where it strains.** The strip is flat text: the result is serialized and cut at 600 characters (`app.js:1477-1479`), and the one path it shows is the run log file, not the job directory (`app.js:1465`), so `request.json`, `result.json`, and `stderr.log` are not surfaced. A run that fails before an attempt is recorded has only the top-level error to show. The browser's display of these fields has no test, so the promise rests on the server payload.
