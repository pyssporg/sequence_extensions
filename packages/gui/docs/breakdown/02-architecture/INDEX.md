---
title: GUI architecture
summary: How the GUI is organized to meet its requirements — process split, message flow, and the engine border
---

# GUI architecture

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-029** [How the GUI is split into processes](how-the-gui-is-split-into-processes.md) — Browser, API, job manager, worker subprocess, engine adapter
- **INFO-030** [Why every job runs in a subprocess](why-every-job-runs-in-a-subprocess.md) — Fresh imports, crash isolation, and a process group to kill
- **INFO-031** [How overrides reach the engine](how-overrides-reach-the-engine.md) — GUI edits the plan document per occurrence; the engine owns matching and precedence rules
- **INFO-032** [How the browser learns about a running job](how-the-browser-learns-about-a-running-job.md) — Per-job log directory, JSONL tail, SSE events
- **INFO-033** [What crosses the wire between API and worker](what-crosses-the-wire-between-api-and-worker.md) — One contracts module for the process models; the plan crosses as a plain JSON document
- **INFO-034** [How project paths are confined](how-project-paths-are-confined.md) — Every file path resolves inside the project root
- **INFO-035** [How the graph is laid out offline](how-the-graph-is-laid-out-offline.md) — Layered SVG computed in the browser, no CDN
- **INFO-047** [How the GUI stays decoupled from the engine](how-the-gui-stays-decoupled-from-the-engine.md) — Six distributions in one repo; the GUI is its own distribution behind the umbrella's GUI extra, with a one-way dependency on the public headless run API plus the plan schema
<!-- pb:index:end -->
