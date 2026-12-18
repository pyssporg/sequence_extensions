---
id: INFO-064
type: info
title: Stress-hardening critical and high findings
summary: Two critical hangs and two high-severity bugs, each fixed with its named regression test
date: 2026-12-15
status: current
---

# Stress-hardening critical and high findings

## Purpose

The engineer judging a hardening fix uses this node to see each critical and high finding, its
disposition, and regression evidence; without it, a fixed hang or wrong-function bug has no proof.

---

These findings belong to (Stress-hardening findings and dispositions) `INFO-014`.

- C1 (critical): a run hangs in drain when attempt finalization raises; triggers are cyclic/deep result,
  lone surrogate, non-UTF-8 path, broken `__str__`, log I/O error. Attempts settle unconditionally; log
  failure fails the attempt; `jsonable` marks cycles/depth and describes unprintables; safe UTF-8 bytes;
  `_contains_dependency` guards. Evidence: `test_cyclic_result_returns_and_is_marked`,
  `test_submitted_cyclic_child_does_not_hang`, `test_unencodable_surrogate_result_is_logged`,
  `test_non_utf8_path_result_is_logged`, `test_deep_result_is_marked_instead_of_crashing`,
  `test_broken_str_result_is_described`, `test_log_write_failure_fails_the_run_instead_of_hanging`.
- C2 (critical): zero-delay retries recurse; about 495 hang a clean interpreter, sooner on a deep stack,
  and run timeout cannot escape. One iterative attempt loop; callbacks/timers start the next attempt on a
  new stack; retries never nest. Evidence: `test_many_zero_delay_retries_do_not_recurse`,
  `test_many_zero_delay_retries_can_succeed_on_the_last_attempt`.
- H1 (high): process workers execute the wrong function for lambdas/factory closures with a colliding
  qualname, so the log names the wrong result. A unique counter-suffixed pickle alias per `NodeFunction`;
  resolved wrappers reuse it. Evidence: `test_process_lambdas_execute_their_own_function`,
  `test_process_factory_closures_execute_their_own_function`.
- H2 (high): `RecursiveFuture` stays pending when a body raises `SystemExit`/`KeyboardInterrupt`, and
  `pool.result` times out. Wrap non-`Exception` as `RuntimeError` and settle; `forward_result` does the
  same. Evidence: `test_graph_future_settles_system_exit`.
