---
id: CP-080
type: capability
title: Discover what a module can run
summary: A host program or pipeline asks a module what it can run and gets its @node names and parameter surface before anything executes
date: 2026-12-14
status: current
---

# Discover what a module can run

## Purpose

The integrator deciding what a module can run uses this capability to get its
node names and each node's parameters before a run; without it, every host
rescans the module or guesses a name.

---

A host or pipeline needs to see what a module exposes before it selects a root or builds a plan. It names the module and gets every `@node` callable keyed by node name, in name order; each callable carries the function's signature, so its parameters are read without executing it. The shell `--list` form prints the same node names with each one's first docstring line and exits without reading a plan.

**The request** is "tell me what this module can run before anything runs."

**The goal** is to name a module once and learn its node names and each node's parameter surface, so that selection and planning are not guesses.

**The observable outcome** is that every `@node` function in the module is reported by node name, sorted; a module with no nodes says so; a duplicate node name is refused rather than resolved; the shell listing prints the names and first docstring lines and exits `0` with no plan; and no node runs and no run record is written.

1. `find_nodes(module)` returns every `@node` callable keyed by node name, sorted by name.
2. The returned object is the decorated node, still callable, so its parameters are read from its signature without running it.
3. Two different objects under one node name raise `ValueError` naming the node and module instead of choosing one.
4. `flow-runner --module MODULE --list` prints each node name and its first docstring line, prints `(none found)` for a module with no nodes, and exits `0` without a plan.
5. Discovery executes no node and writes no run record.

**The evidence** is `packages/runner/tests/test_runner.py:111` (`test_find_nodes_scans_the_module`) and `packages/runner/tests/test_runner.py:177` (`test_list_flag_prints_flows`). Those tests prove the node scan and the listing; no test reads a signature from a discovered node, and the listing does not print parameter values, so the parameter surface is the API's shape (`_internal/discovery.py:19`, `headless.py:251`) rather than a tested outcome. The duplicate-name refusal is `_internal/discovery.py:32`, also untested.

**Where it fits.** It precedes (Run a flow from a host program) `CP-057`: a host that discovers first can then make the one run call. It also feeds (Produce a plan without running) `CP-081`, which turns a discovered flow into a plan with no run, and the run that plan later starts is read as (Read the verdict of a headless run) `CP-082`.

**Where it strains.** It scans module attributes through `dir(module)`, so a node it cannot see is a node it does not report, and a duplicate node name is refused rather than resolved. The shell listing stops at names and first docstring lines; a caller that needs parameter values inspects the returned callables itself.
