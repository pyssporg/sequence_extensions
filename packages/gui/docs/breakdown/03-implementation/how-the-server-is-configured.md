---
id: INFO-039
type: info
title: How the server is configured
summary: CLI flags, environment fallback, and timeouts
date: 2026-11-12
status: current
---

# How the server is configured

## Purpose

The operator starting the server uses this leaf to know its flags, defaults, and timeouts; without it, the start command is guesswork.

---

`seq-ext-gui` takes three flags, falls back to an environment variable, and starts uvicorn with two timeouts.

- `seq-ext-gui` takes `--host`, `--port`, and `--project-root`.
- The defaults are `127.0.0.1` and port `8765`.
- The loopback bind is deliberate: reaching other machines is an explicit flag change, not a default.
- `seq-ext-gui` is the single explicit start command, and its flags name the project root and the address to open (`REQ-002`).
- `SEQ_EXT_GUI_PROJECT_ROOT`, else the current directory, sets the root; a non-directory is a parser error.
- `PUT /api/root` accepts an absolute directory and re-points browsing and new jobs.
- `create_app` defaults to 120 s for evaluate and 600 s per execute job.
- `cli.py` calls `uvicorn.run(create_app(root), host=..., port=...)`.
