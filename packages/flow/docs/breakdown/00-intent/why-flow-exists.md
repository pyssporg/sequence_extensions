---
id: INFO-056
type: info
title: Why flow exists
summary: Policy, identity, and audit are one reason, and the run layer serves authoring, parallel and isolated work, cancellation, planning, override, reuse, embedding, and readback around dependency-ordered execution
date: 2026-12-22
status: current
---

# Why flow exists

## Purpose

The engineer placing a change in the run layer uses this node to see why policy, identity, and audit are one reason and which campaign outcomes it serves; without it, that reason splits and verification stops.

---

`flow` exists because a campaign must stay verifiable after it runs. Policy, identity, and audit are one thing: one run boundary, one verdict, and one complete record carrying the policy that applied and the identity of every occurrence. Dependency ordering belongs below; this layer adds the run around it and keeps each step an ordinary function, so no second execution model appears.

The run layer serves the campaign author across the capabilities: parallel work within a chosen bound, isolated work that can be stopped, several campaigns side by side, dependency ordering with blocked steps skipped and cycles refused, deterministic retry, delay, and time limits, cancellation that stops new work and records pending steps as skipped, reusable sub-campaigns as one step, and embedding with per-call settings. Before a run, inspection opens only permitted work without writing a record, a plan describes the shape while executing nothing and may omit work a run later reveals, settable inputs are listed, and a one-occurrence override previews its effect while explicit code still wins. After a run, the record answers which occurrence ran, under what policy, how many attempts it took, and how it ended; a compact account and a failure set are readable, two runs can be compared for identical execution facts, and an opt-in reference-stable record drops timing noise for plain diffing.

Splitting policy, identity, and audit loses the point: policy alone leaves a declared retry with no record of what it did; a record alone shows attempts but not the policy behind them; identity alone names an occurrence whose verdict lives elsewhere. Only one boundary owning the budget, policy resolution, and record keeps them attached. The same guarantees serve the author, who keeps scheduling, packaging, and interface concerns outside, and the host embedder, who keeps command-line and interface concerns outside. What the engine refuses and how success is measured is (What flow refuses and the success measure) `INFO-057`.
