---
id: INFO-037
type: info
title: What the HTTP API exposes
summary: Endpoints, payloads, and error mapping
date: 2026-11-12
status: current
---

# What the HTTP API exposes

## Purpose

The reader calling or changing the local server uses this leaf to see the HTTP endpoints and their error mapping; without it, the browser-to-server contract is unclear.

---

The API is a same-origin JSON surface plus one SSE stream; evaluate, discover, and resolve are synchronous and execute is a background job.

- `GET /api/health` returns version and project root.
- `GET /api/tree` and `GET /api/file` list and read `.py` and `.json` files; there is no write endpoint.
- `POST /api/evaluate` runs a plan-mode worker and returns its `PlanResult` directly. Strict `expand_auto=False` invokes no node body; enabled effective-auto expansion can execute permitted work after overrides, and neither mode writes a run record.
- `POST /api/discover` imports the module in a discover-mode worker and returns its `DiscoverResult` directly.
- `POST /api/resolve` runs a resolve-mode worker and returns its `ResolveResult` directly; it resolves an explicit target or effective-auto exploration, can execute dependencies and write artifacts, writes no run log, and returns provisional snapshots. A target must give `path` and `instance` both or neither and an `instance` of at least 1, or the request is rejected with HTTP 422.
- `POST /api/execute` returns `{"job_id": ...}` immediately, is the only endpoint that writes a run log, and the finished job carries an `ExecuteResult`.
- The job endpoints are `GET /api/jobs/{id}`, `GET /api/jobs/{id}/events`, and `POST /api/jobs/{id}/cancel`.
- `ValueError` maps to 400, and an unknown job id maps to 404.
- `/` serves `index.html` and `/static` serves the assets, both no-cache.
