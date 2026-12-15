---
id: CP-082
type: capability
title: Read the verdict of a headless run
summary: The host program or pipeline owner reads one finished unit's status, duration, log path, and result from a single projection before deciding the next step
date: 2026-12-14
status: current
---

# Read the verdict of a headless run

## Purpose

The host program or pipeline owner deciding the next step uses this capability
to read a finished run's status, duration, log path, and result from one
projection; without it, each caller re-derives the verdict from the raw run.

---

When a run finishes, `HeadlessRun.to_dict()` returns `flow_name`, `plan`, and a `run` projection carrying `status`, `result`, `run_id`, `node`, `duration_ms`, `attempt`, `started`, `ended`, `log`, `error`, and `failed_nodes`. A plan-only unit projects `run` as `None`. The `flow-runner` adapter maps a run to exit codes `0` ok, `1` the run raised, and `2` a usage or configuration error, so a pipeline branches on the number.

**The request** is "tell me how the run ended, and where its record is."

**The goal** is to read one finished unit's verdict and its evidence — status, duration, log path, and result — without opening the run log or parsing free text.

**The observable outcome** is that the projection names the verdict, the duration, the log path, and the result; a non-JSON result comes back as plain data; an `ok` run names its node, has no error and no failed nodes, and points at a log that exists; a pipeline sees `0`, `1`, or `2`; and a plan-only unit reports no verdict.

1. `to_dict()["run"]["status"]` names the verdict, and `duration_ms`, `log`, and `result` carry the duration, log path, and result.
2. The result passes through the runner's deterministic JSON-safe projection, so a non-JSON value such as a set comes back as plain data.
3. A run reported `ok` names its node, has `error` `None` and `failed_nodes` empty, and reports a log path that exists.
4. The adapter's exit codes are `0` ok, `1` the run raised, and `2` a usage or configuration error, so a pipeline branches without parsing stdout.
5. A plan-only unit has `run` `None` and reports no verdict.

**The evidence** is `packages/runner/tests/test_headless.py:264` (`test_to_dict_projects_flow_plan_and_run`), `packages/runner/tests/test_headless.py:301` (`test_result_is_projected_through_the_json_safe_projection`), and `packages/runner/tests/test_runner.py:177` (`test_failing_flow_exits_one`) plus the exit-`2` cases in the same file. The tests prove the successful projection and the exit codes; they do not assert `to_dict` for a failed run — that path raises before a `HeadlessRun` is returned, and the adapter reports it as exit `1` with the run account on the exception. Exit codes are recorded in `reference.md`.

**Where it fits.** It consumes (Run a flow from a host program) `CP-057`; discovery that chose the flow is (Discover what a module can run) `CP-080`, and the plan seen before the run is (Produce a plan without running) `CP-081`. The shell's exit-code contract is (Start runs from a shell or pipeline) `CP-028`.

**Where it strains.** The library returns a projection, not a process exit code: a host that embeds the API branches on `status` and `error`, while only the `flow-runner` adapter turns the same verdict into `0`, `1`, or `2`. The projection is read after the unit returns; it is not a live progress stream.
