---
id: CP-029
type: capability
title: Keep a run log byte-stable for reference storage
summary: A pipeline or test owner can store a reference run log that is byte-identical across identical runs, including awkward result values, while normal runs keep real timing
date: 2026-10-19
status: current
---

# Keep a run log byte-stable for reference storage

## Purpose

The pipeline or test-suite owner storing golden log files uses this capability to make identical runs produce identical files; without it, clock readings, durations, placement, and run identity churn the stored file.

---

A pipeline or test-suite owner keeps golden run-log files in version control and needs the same campaign to rewrite the same bytes, while normal runs still show real timing and placement. The owner opts a run into reference storage instead of changing the campaign. Awkward result values — nested structures, mixed-type collections, and awkward text — are recorded reproducibly as parseable plain data, so they do not change the stored bytes.

**The request** is "keep this run's stored log identical across identical runs, even with awkward results, without making normal runs fake."

**The goal** is a stored reference log that is byte-stable for the same code and inputs while every execution fact stays real: what ran, where in the step tree, on which inputs, and with which outcome.

**The observable outcome** is that a reference run writes a byte-identical file when run again, whether work ran concurrently or in series; a later sequential reference run replaces that file rather than accumulating lines, and two reference runs that would write the same file at once are refused. A normal run still records real timing and placement, and repeated submissions stay distinct entries rather than collapsing into one.

1. Reference storage is off by default; turning it on changes the stored file for that run, not the campaign's logic or result.
2. The same code and inputs produce the same reference bytes, including when independent work finishes in a different order or runs concurrently; nested structures, mixed-type collections, and awkward text are recorded reproducibly as parseable plain data.
3. A changed execution fact changes the stored log; repeated submissions remain separate occurrences with their own outcomes.
4. Normal runs keep real clock readings, durations, and placement, so only a reference run promises byte stability.
5. Two reference runs cannot write the same file at the same time; a later sequential run replaces the file.

**Where it fits.** Semantic comparison of two runs is (Verify two runs executed identically) `CP-025`; byte stability inside a composed network is (Reuse a sub-workflow as one step) `CP-030`.

**Where it strains.** Only a reference run is byte-stable; normal runs retain real timestamps and placement. A reference run targets one file, so concurrent writers to the same file are refused and a later run replaces the file. Reference storage replaces timing, placement, and identity noise without rewriting execution facts. The decision to offer reference storage is recorded in the product-wide decision archive.
