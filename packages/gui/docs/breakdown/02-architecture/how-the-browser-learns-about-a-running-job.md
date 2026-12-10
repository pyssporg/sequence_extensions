---
id: INFO-032
type: info
title: How the browser learns about a running job
summary: Per-job log directory, JSONL tail, SSE events
date: 2026-11-12
status: current
---

# How the browser learns about a running job

## Purpose

The reader wiring the live view uses this leaf to see how a running job's records reach the browser; without it, the view would poll or wait for the end.

---

The browser follows a running job through an SSE stream fed by the job's JSONL run log.

- Each job owns `.seq_ext_gui/jobs/<id>/logs` with one `*.jsonl` file.
- The stream loop reads new complete lines every 150 ms.
- `status` reports the job state, `log` one parsed record, and `done` the final result; `done` closes the stream.
- Each log event carries an index as its SSE id, so `Last-Event-ID` resumes after that index.
- Each finished attempt appends one record; an attempt still in flight appends nothing yet.
- The job's status stops reporting itself as running only after the last record has been sent.
- Records are read from the log as they are written, never held until the job completes.
- Records arrive while the run still runs (`CP-062`).
