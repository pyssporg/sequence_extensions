# Planning — see and tune a flow plan before it runs

## Purpose

The planning journeys let a user see and tune a flow plan before anything runs, then export it as JSON text for an external diff.

---

## How to read this folder

Enter through `INDEX.md`. Read the leaves for what a user must be able to do with a plan before executing it: see the graph (`CP-031`), see its settable inputs (`CP-086`), override one occurrence (`CP-033`), see the override's effect (`CP-034`), and diff two plan exports (`CP-035`). They hold needs only; the plan document's shape and the override contract are `02-architecture/` (`INFO-049`, `INFO-011`), so go there for the delivered design.
