# 04-verification — GUI Verification

How the GUI is proven: the suite levels, CI, the end-to-end acceptance run, and the gaps left open.

## What this folder answers

This folder answers how we know the GUI works: the levels, the end-to-end acceptance run, CI, and what is deliberately not verified. Read it before claiming a GUI change is done, or when adding a test and choosing its level.

## Boundary

This folder holds evidence only. The design under test is in the architecture layer. The engine's test strategy stays in the parent umbrella breakdown, and the stress findings stay in the parent flow breakdown.

## How to read this folder

Enter through `INDEX.md` — its generated `## Contents` lists the direct children with one-line summaries — then open the leaf that owns the concern.
