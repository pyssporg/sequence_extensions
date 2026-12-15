---
id: INFO-047
type: info
title: Boundaries and library commitments
summary: The library-border commitment, out-of-scope items, and layer boundaries for the workspace vision
date: 2026-12-15
status: current
---

# Boundaries and library commitments

## Purpose

The engineer deciding what the workspace refuses to build or expose uses this node to see its library-border commitment and scope limits; without it, scope creep and internal-object crossings go unstated.

---

The workspace keeps a library border: a standard artifact crosses first when one exists, and when no standard covers the need only a documented public API type may cross, never internal modules, private objects, or adapter-only structures. A node payload is data the caller already owns; the engine does not reach into another project's internals to build or interpret it.

Out of scope are replay by re-execution (the log proves what ran; re-running is a fresh run), distributed execution beyond recipes (no scheduler adapters, no cluster runtime), and workflow XML, node trees, adaptation, and an artifact store.

This leaf owns the vision boundaries. The capability catalog belongs in the product layer, engine design in architecture, direction pointers and open candidates in evolution, and recorded decisions in the archive.
