---
id: CP-082
type: capability
title: Store reference logs reproducibly
summary: A stored reference log keeps the same bytes across identical runs, including awkward result values, while normal logs stay real
date: 2026-12-15
status: current
---

# Store reference logs reproducibly

## Purpose

The pipeline owner storing and comparing golden log files uses this capability to keep every stored line reproducible across runs; without it, completion order, container shape, and awkward text change the bytes.

---

A pipeline owner stores reference logs and expects rerunning the same campaign to rewrite the same file, even when results contain nested structures, mixed-type collections, or awkward text. The owner needs the stored lines stable without flattening execution facts into placeholders.

**The request** is "keep the reference log byte-stable even when results are awkward or work finishes in a different order."

**The goal** is a stored reference log whose lines remain the same usable plain data across runs, regardless of when work completed or how a result container was shaped.

**The observable outcome** is that two identical runs write byte-identical reference files, whether work ran concurrently or in series; unchanged execution facts produce unchanged bytes; repeated submissions of one step remain distinct occurrences; and nested structures, mixed-type collections, and awkward text are recorded reproducibly as parseable plain data. A changed execution fact changes the bytes, and normal runs are not governed by this reproducibility.

1. Two identical runs produce byte-identical reference files whether work ran concurrently or in series.
2. Every line is valid plain JSON and stays the same across runs, including nested structures, mixed-type collections, and awkward text.
3. Repeated submissions of one step remain distinct occurrences in the stored log.
4. A changed input, retry count, or outcome changes the bytes.
5. Normal runs keep real timing and placement and are not byte-stable.

**Where it fits.** The opt-in reference switch, file replacement, and concurrent-writer refusal are (Keep a run log byte-stable for reference storage) `CP-029`; semantic comparison is (Verify two runs executed identically) `CP-025`; nested fan-out byte stability is (Reuse a sub-workflow as one step) `CP-030`.

**Where it strains.** Reference storage replaces timing, placement, and identity noise, so a changed execution fact changes the file; it never rewrites execution facts. It applies to the reference log the owner opts into, not to normal runs.
