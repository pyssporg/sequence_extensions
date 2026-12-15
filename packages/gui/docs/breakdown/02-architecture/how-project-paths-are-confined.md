---
id: INFO-034
type: info
title: How project paths are confined
summary: Every file path resolves inside the project root
date: 2026-11-12
status: current
---

# How project paths are confined

## Purpose

The reader checking what files the GUI may touch uses this leaf to see how paths stay inside the project root; without it, browsing could escape into the host filesystem.

---

Every accepted path is resolved and then checked to sit inside the configured project root.

- The root is `--project-root`, else `SEQ_EXT_GUI_PROJECT_ROOT`, else the current directory.
- A resolved path must equal the root or sit under it, and traversal or symlink escapes fail.
- The tree lists directories plus `.py` and `.json` files and skips hidden entries and `__pycache__`, `.git`, `.venv`, `runs`, and `.seq_ext_gui`.
- Only UTF-8 `.py` and `.json` files are read.
- The GUI writes no project files: the API exposes no project-file write endpoint, and the browser imports or exports plans instead.
- A confinement failure becomes HTTP 400.
