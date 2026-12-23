---
id: CP-086
type: capability
title: See the settable inputs of a flow before a run
summary: The operator can see every settable input on the flow and each step with its type, whether it is required, and its default; a value supplied by another step is not settable
date: 2026-12-15
status: current
---

# See the settable inputs of a flow before a run

## Purpose

The operator tuning a campaign uses this capability to see every settable input on the flow and each step with its type, whether it is required, and its default; without it, tuning is guessed from code or a failed run.

---

The operator tuning a campaign asks what can be tuned on the flow and each step before it runs. The answer is a complete input surface: every settable input on the flow and each step with its type, whether it is required, and its default; a value supplied by another step is not a settable input.

**The request** is "what can I tune on the flow and each step before it runs?"

**The goal** is a complete input surface with each settable input's type, whether it is required, and its default, without naming a dependency-supplied value as settable.

**The observable outcome** is that every settable input on the flow and each step appears with its type, whether it is required, and its default; dependency-supplied values are not settable.

1. Every settable input on the flow and each step appears with its type, whether it is required, and its default.
2. A value supplied by another step is not presented as settable.
3. The same flow and inputs give the same input list.
4. The list covers the inputs the plan was given; changing inputs can change the list.

**Where it fits.** The pre-run plan's known structure and deterministic export are (See a flow before it runs) `CP-031`; setting root inputs and step policy is (Set a flow's parameters outside the code) `CP-026`; choosing a value is (Override an input for one node occurrence) `CP-033`.

**Where it strains.** The list covers only the inputs the plan was given; changing inputs can change the list, and what a run actually did is (See what a run did) `CP-024`.
