---
id: IMP-018
type: imp
title: Pickle payload tier for run-log values
summary: Serialize.jsonable falls back to str() for values JSON cannot express; an optional deferred pickle sidecar would preserve full structure
date: 2026-10-14
status: selected
---

# Pickle payload tier for run-log values

## Purpose

The flow maintainer deciding whether structured non-JSON values can be kept in a run log uses this item to see the deferred pickle payload option and its cost; without it, the str fallback's loss is undocumented.

---

Candidate, not selected. Deferred to a later phase: on demand only.

`Serialize.jsonable` (`packages/flow/src/sequence_extensions/flow/_internal/recording/serialize.py:93-109`) serializes what JSON knows and falls back to `str(value)` for the rest, so the log loses structure for exotic results such as custom objects and arrays. The convention of returning a `Path` and logging the path plus sha256 covers the real cases; structured inline values are a convenience. No current failing use case exists, and the `str()` fallback is lossy but truthful (`serialize.py:108-109`).

## Proposal and cost

An optional deferred pickle tier would pickle a non-JSON value to a sidecar file next to the log; the record would carry the path plus sha256, the same shape as the Path convention. Pickle stays a payload cache for rare manual re-execution, never the record itself, because it is opaque, version-fragile, and unsafe on untrusted logs.

The cost is a `SCHEMA_VERSION` bump (`packages/flow/src/sequence_extensions/flow/_internal/recording/runlog.py:50`) and reader support in `RunLog.records` (`runlog.py:303`). Pickles are not stable across Python versions, so audit value decays, and determinism review requires that unpickling never runs on an untrusted log.
