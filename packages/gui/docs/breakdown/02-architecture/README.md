# 02-architecture — GUI Architecture

How the GUI is organized to meet its requirements: process split, message flow, and the engine border.

## What this folder answers

This folder answers how the GUI is organized and where its edge with the engine lies: the processes, subprocess isolation, overrides, the live log, the API/worker wire, path confinement, offline layout, and engine decoupling. Read it before changing a process boundary or the API/worker contract, or before touching anything on the engine border.

## Boundary

This folder holds the organizing design only. Files, endpoints, and flags are in the implementation layer; the proof is in verification. Engine-internal architecture stays in the parent umbrella and flow breakdowns.

## How to read this folder

Enter through `INDEX.md` — its generated `## Contents` lists the direct children with one-line summaries — then open the leaf that owns the concern.
