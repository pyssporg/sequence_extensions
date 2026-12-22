---
id: INFO-058
type: info
title: Flow policy and parameters
summary: Policy precedence field by field, read-only code-bound parameters, and executor keywords that never enter records
date: 2026-12-22
status: current
---

# Flow policy and parameters

## Purpose

The engineer resolving or overriding node policy uses this node to know policy precedence, read-only parameter rules, and executor keywords; without it, overrides land on the wrong layer or enter records.

---

Policy fields are `retries` (default `0`), `retry_delay_seconds` (default `0.0`), `timeout` (default `None`, per attempt),
and `save_payloads` (boolean, default `False`). Policy precedence is explicit code override (`override(policy=...)`),
then plan policy, then an `@node` keyword, then the built-in default, applied field by field. The log records the
effective values and each field's source (`code`, `plan`, `node`, `builtin`); plan policy and export carry the
optional `save_payloads` field owned by (Flow-plan/3 is the wire contract) `INFO-049`.

A code-bound parameter is read-only with its reason; an override naming it is refused before the run. A
dependency-supplied parameter is read-only (`supplied by another step`); a parameter forwarded from another node's
parameter remains settable. Parameter specs and resolved invocation propagation use futures
`RecursiveFuture.describe_call`; plan signature descriptors use `describe_parameters`, and raw fallback call slots
come from the future's public `arguments`. Flow retains no parameter layout or raw-call cache. Attempt defaults and
runtime validation come from futures `AttemptPolicy`; the flow policy rule table remains the plan/schema mapping, including flow-owned `save_payloads`. Sparse layers and provenance retain the precedence above. Policy and input
mutations sync the occurrence's persistent future through futures `override_policy`/`reset_policy` and `override`/`reset_input`/`override_arguments`/`reset_arguments`.

There is no global configuration and no run-options object: executor keywords are `pool`, `max_workers`,
`process_workers`, `log`, `summary`, `fixed_clock`, and `name`. Option values never enter records; `fixed_clock`
shapes the log.

This node owns the layer's policy semantics and executor option surface, and excludes the futures library, which
owns retry, backoff, per-attempt timeout, process kill, and attempt callbacks. The public engine split is (Flow engine — graph
value, executor service, and the run log) `INFO-011`.
