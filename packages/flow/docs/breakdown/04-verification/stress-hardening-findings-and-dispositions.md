---
id: INFO-014
type: info
title: Stress-hardening findings and dispositions
summary: Adversarial probes found two hangs, a process-mode wrong-function bug, and determinism/audit holes; every item is fixed or documented with a regression test
date: 2026-10-22
status: current
---

# Stress-hardening findings and dispositions

## Purpose

The engineer judging a hardening fix uses this node to see each adversarial finding, its
disposition, and its regression evidence; without it, a fixed hang or determinism hole has no
recorded proof.

---

Adversarial probes ran against 3.0.0: fork-isolated cases, hard timeouts, hash-seed subprocesses.
Every item is fixed or documented; every fix has a named regression test.

- Critical and high findings and dispositions are (Stress-hardening critical and high findings) `INFO-064`.
- Medium findings and dispositions are (Stress-hardening medium findings) `INFO-065`.
- Low findings and dispositions are (Stress-hardening low findings) `INFO-066`.
- The limits, regression verification, and boundaries of this record are (Stress-hardening limits and verification) `INFO-060`.
