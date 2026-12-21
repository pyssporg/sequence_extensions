---
title: GUI implementation
summary: The concrete assets — modules, endpoints, flags, worker protocol, plan validation, and the engine wiring
---

# GUI implementation

## Contents

<!-- pb:index:start -->
<!-- GENERATED FILE — do not edit. Regenerate with `bdf registers`. -->
- **INFO-036** [Which files make up the package](which-files-make-up-the-package.md) — Module roles under packages/gui/src/seq_ext_gui, tests under packages/gui/tests, packages/gui/docs/gui.md, package-owned config
- **INFO-037** [What the HTTP API exposes](what-the-http-api-exposes.md) — Endpoints, payloads, and error mapping
- **INFO-038** [How the worker is invoked](how-the-worker-is-invoked.md) — argv request and result files, exit codes, working directory
- **INFO-039** [How the server is configured](how-the-server-is-configured.md) — CLI flags, environment fallback, and timeouts
- **INFO-040** [What the browser UI consists of](what-the-browser-ui-consists-of.md) — Six static files, pure plan and run modules, plan import/export panel, SVG graph, no build step
- **INFO-041** [How the engine dependency is wired](how-the-engine-dependency-is-wired.md) — Editable install of the six workspace packages; the GUI is a sibling distribution pulled by the umbrella's gui extra, schema from the installed engine
- **INFO-048** [How a plan document is validated](how-a-plan-document-is-validated.md) — schema.py loads the installed engine artifact, caches a draft 2020-12 validator, reports capped path errors
<!-- pb:index:end -->
