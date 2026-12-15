# 03-implementation — GUI Implementation

The concrete assets: modules, endpoints, flags, worker protocol, plan validation, and the engine wiring.

## What this folder answers

This folder answers with what concrete assets the GUI is realized: module roles, the HTTP surface, worker invocation, server configuration, the browser UI, the engine dependency, and plan validation. Read it before touching a module, endpoint, flag, or dependency declaration, or when checking how a plan document is validated against the engine artifact.

## Boundary

This folder holds assets only. The design they realize is in the architecture layer; how to run them is in the operation layer. The engine's own asset map stays in the parent umbrella breakdown.

## How to read this folder

Enter through `INDEX.md` — its generated `## Contents` lists the direct children with one-line summaries — then open the leaf that owns the concern.
