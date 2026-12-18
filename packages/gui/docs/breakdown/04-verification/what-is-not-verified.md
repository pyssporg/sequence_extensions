---
id: TEST-004
type: test
title: What is not verified
summary: Browser automation, opaque values, nested composites
date: 2026-11-12
status: current
---

# What is not verified

## Purpose

The reader claiming GUI coverage uses this leaf to see which areas lack automated proof; without it, untested paths look verified.

---

Five areas have no automated proof: the browser path, opaque values, nested composites, long runs, and non-Linux hosts.

- No automated browser test runs in CI; the evaluate-resolve-edit-execute walkthrough is manual.
- Non-JSON values are read-only and cannot round-trip through an edit.
- Work created inside a non-root step appears only after resolving that node; nested composites beyond that resolved expansion are not shown.
- No soak test covers a long-running job.
- CI runs Ubuntu only, so no Windows or macOS check exists.
