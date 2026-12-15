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

The API is a same-origin JSON surface plus one SSE stream; evaluate is synchronous and execute is a background job.

- `GET /api/health` returns version and project root.
- `GET /api/tree` and `GET /api/file` list and read `.py` and `.json` files; there is no write endpoint.
- `POST /api/evaluate` runs a plan-mode worker and returns its `WorkerResult` directly.
- `POST /api/execute` returns `{"job_id": ...}` immediately.
- The job endpoints are `GET /api/jobs/{id}`, `GET /api/jobs/{id}/events`, and `POST /api/jobs/{id}/cancel`.
- `ValueError` maps to 400, and an unknown job id maps to 404.
- `/` serves `index.html` and `/static` serves the assets, both no-cache.
