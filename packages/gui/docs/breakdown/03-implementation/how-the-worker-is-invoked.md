---
id: INFO-038
type: info
title: How the worker is invoked
summary: argv request and result files, exit codes, working directory
date: 2026-11-12
status: current
---

# How the worker is invoked

## Purpose

The reader maintaining the worker entry point uses this leaf to know how the worker is invoked and what it returns; without it, exit codes and result files are guesswork.

---

The worker runs once as `python -m seq_ext_gui.worker <request.json> <result.json>`.

- The input is one `WorkerRequest` file; `mode` selects `plan`, `discover`, `resolve`, or `execute`.
- The worker loads the flow module and passes the flow file's parent as `cwd` to the headless run; the request has no separate `cwd` field.
- The worker always writes the result file, including a handled flow error with `ok=false`.
- Exit code is 0 for a handled result and non-zero for a worker crash.
- stdout and stderr stay silent except a short traceback on crash.
