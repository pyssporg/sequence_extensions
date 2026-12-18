---
id: CP-084
type: capability
title: Know which policy setting wins
summary: Explicit code outranks an external plan, which outranks the step's own declaration, which outranks the built-in default, separately for retry count, pause, time limit, and payload capture
date: 2026-12-15
status: current
---

# Know which policy setting wins

## Purpose

The engineer setting a step's policy from both code and an external plan uses this capability to
know which setting wins for each value; without it, a plan value and a code value are attributed to
the wrong origin.

---

When code, an external plan, and a step's own declaration all describe the same step, the engineer needs to know which value each attempt actually uses. The order is explicit code first, then the external plan, then the step's own declaration, then the built-in default, applied separately to retry count, pause, time limit, and payload capture.

**The request** is "when code and the plan both set a step's policy, which value wins for this attempt?"

**The goal** is to predict the effective retry count, pause, time limit, and payload-capture switch and see which origin won for each value.

**The observable outcome** is that explicit code outranks the plan, the plan outranks the step's own declaration, and the declaration outranks the built-in default, value by value. Because the order applies to each value separately, one attempt can mix origins. A loaded plan supplies concrete values for retry count, pause, and time limit, and may carry the optional boolean payload-capture setting; where the plan supplies a value, it comes from the plan unless explicit code outranks that value. The record reflects the winning origin for each value.

1. An explicit code setting for one value wins over the plan while the other values keep the plan's settings.
2. A plan value wins over the step's own declaration, and the step declaration wins over the built-in default.
3. A loaded plan supplies concrete values for retry count, pause, and time limit, and may supply the optional payload-capture setting; a supplied value beats the step declaration unless code overrides it.
4. One attempt may show mixed origins, with each value attributed to the layer that won.
5. Precedence is decided before the run, so the record matches the value the attempt used.

**Where it fits.** The effective policy shown per attempt is (See the policy an attempt actually used) `CP-078`; tuning without editing code is (Set a flow's parameters outside the code) `CP-026`.

**Where it strains.** A plan supplies concrete values for all three timing settings, so editing one plan setting changes the reported origin of all three unless code outranks individual values; the payload-capture setting is optional in the plan. An origin names where a value came from, not the caller's intent.
