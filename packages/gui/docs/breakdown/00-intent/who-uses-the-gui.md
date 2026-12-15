---
id: INFO-026
type: info
title: Who uses the GUI
summary: Flow authors build; flow operators run and tune existing flows
date: 2026-11-12
status: current
---

# Who uses the GUI

## Purpose

The reader deciding which workflow role the GUI serves uses this leaf to separate the flow author from the flow operator; without it, the UI is designed for one undifferentiated user.

---

The GUI serves a flow author who writes the `@node` module and a flow operator who runs a prepared flow.

- The flow author needs the node graph, flow names, and the run log to debug a module that fails (Why the GUI exists) `INFO-025`.
- The flow author does not need a node-body editor; `@node` code stays in the author's editor (What is out of scope) `INFO-027`.
- The flow operator needs flow selection, plan import or export, root and unbound node parameters, node policy, run options, then Execute.
- The flow operator does not need Python editing, scheduling, or HPC submission (What is out of scope) `INFO-027`.
- Both roles use one local UI with no accounts or roles.
