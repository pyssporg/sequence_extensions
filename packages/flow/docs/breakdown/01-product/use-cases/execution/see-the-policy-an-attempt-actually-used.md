---
id: CP-078
type: capability
title: See the policy an attempt actually used
summary: Each executed attempt's record shows the effective retry count, pause, time limit, and payload-capture switch, and where each value came from
date: 2026-12-14
status: current
---

# See the policy an attempt actually used

## Purpose

The engineer checking why an attempt retried, timed out, or saved a payload uses this capability to read the applied
policy and each value's origin; without it, a record value cannot be traced to code, plan, step
declaration, or default.

---

Each executed attempt shows the policy it ran under: how many times it may retry, the pause between attempts, the time limit for each attempt, and whether it saves its payload. The record also shows where each of those values came from — explicit code, an external plan, the step's own declaration, or the built-in default — without the reader opening code or guessing.

**The request** is "what policy did this attempt run under, and where did each value come from?"

**The goal** is to read one record and know the effective retry count, pause, time limit, and payload-capture switch plus the origin of each value.

**The observable outcome** is that every executed attempt shows all four policy values and their origins, and origins may differ within one attempt. A skipped step shows no executed policy, so the reader does not invent one. The values and origins are complete when the run returns and match the policy the attempt actually followed.

1. Every executed attempt shows its effective retry count, pause, time limit, and payload-capture switch.
2. Each value carries its origin: explicit code, external plan, the step's own declaration, or the built-in default.
3. One attempt may mix origins, and the record shows each value's origin separately.
4. A skipped step shows no executed policy, so no origin is invented for it.
5. The values and origins are present when the run returns and name the policy the attempt actually used.

**Where it fits.** Setting policy from an external plan is (Set a flow's parameters outside the code) `CP-026`; deciding which setting wins when code and plan both describe a step is (Know which policy setting wins) `CP-084`; the record is (Audit a run) `CP-020`; the occurrence is (Identify one occurrence among repeats) `CP-077`.

**Where it strains.** An origin names where a value came from, not the caller's intent; a skipped step carries no executed policy to read.
