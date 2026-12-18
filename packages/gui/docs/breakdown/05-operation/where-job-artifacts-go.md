---
id: INFO-044
type: info
title: Where job artifacts go
summary: Per-job request, result, stderr, and run log under the project root
date: 2026-11-12
status: current
---

# Where job artifacts go

## Purpose

The operator inspecting a finished run uses this leaf to find the job's request, result, stderr, and log files; without it, artifacts are hard to locate or confuse with flow output.

---

Each job writes one directory under `<project_root>/.seq_ext_gui/jobs/<id>/` and leaves flow outputs where the flow writes them.

- `request.json`, `result.json`, `stderr.log`, and `logs/` sit in that directory.
- `logs/` holds the single `*.jsonl` run log that SSE tails (How the browser learns about a running job) `INFO-032`.
- Plan-mode jobs use `eval-<hex>` ids, discover jobs use `discover-<hex>`, resolve jobs use `resolve-<hex>`, and execute jobs use a plain hex id.
- `.seq_ext_gui/` is gitignored.
- Node files such as `_out/` go where the flow writes them, not into the job directory.
