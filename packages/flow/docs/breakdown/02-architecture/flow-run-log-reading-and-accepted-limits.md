---
id: INFO-062
type: info
title: Flow run-log reading and accepted limits
summary: RunLog read, filter, and summarize tools, the absent comparison member, and the accepted limits of threads, gather, process workers, and locks
date: 2026-12-21
status: current
---

# Flow run-log reading and accepted limits

## Purpose

The engineer reading a run log or relying on its limits uses this node to see RunLog read tools, the absent comparison member, and accepted limits; without it, a hanging body or unsupported process mode is discovered at run time.

---

The run log is read with these tools and lives under these accepted limits; the
run semantics and record kinds are (Flow run semantics and the run log) `INFO-059`.

- `RunLog.records` reads a log; `RunLog.filter` selects by
  record/node/status/attempt/path; `RunLog.summarize` is the compact per-path
  account. All accept a path or record list.
- `RunLog` ships no comparison member; run and plan comparison are external on
  the plain JSON logs and documents.
- Drain waits for bounded eager threads and detached futures; a node that can hang needs `timeout=`.
- A thread a node body starts does not inherit the run context; calling `run`
  inside a node is rejected.
- `gather` accepts mappings and orderable tuple subclasses; a custom mapping
  resolves to a plain dict.
- Process workers cannot submit or return live futures; a script needs
  `if __name__ == "__main__":`.
- The fixed-clock cross-process lock uses POSIX `flock`; on Windows only the
  in-process lock applies.
