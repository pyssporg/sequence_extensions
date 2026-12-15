---
id: IMP-030
type: imp
title: Automate the browser smoke test
summary: Run the evaluate-edit-execute walkthrough in CI
date: 2026-11-12
status: suggested
---

# Automate the browser smoke test

## Purpose

The GUI maintainer deciding whether the browser walkthrough can run unattended uses this item to bound a CI browser check; without it, the evaluate-edit-execute path stays manual with no automated guard.

---

Can the browser smoke test run in CI instead of by hand? Today the evaluate-edit-execute walkthrough is manual and no automated browser check exists.

The change adds an automated CI browser check of evaluate, edit, and execute. The risk is that a headless browser adds CI time, a new dependency, and flakiness. Acceptance is that CI fails on a broken render or stream without manual steps, so the walkthrough stops depending on hand execution.
