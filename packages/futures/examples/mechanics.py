"""Generic future mechanics, one demonstration per helper.

Shows run_with_timeout's TimedRun states, errors_as_values and ErrorValue,
settle_result, chain, cancel_pending, collect, and wait_all.

Run::

    python packages/futures/examples/mechanics.py
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import Future

from sequence_extensions.futures import mechanics


def _settled(value):
    future = Future()
    future.set_result(value)
    return future


def main(argv=None):
    outcomes = {}

    # TimedRun: value, error, timeout; a timed-out thread is not preempted.
    def boom():
        raise ValueError("boom")

    ok = mechanics.run_with_timeout(lambda: 6 * 7, 5)
    failed = mechanics.run_with_timeout(boom, 5)

    release = threading.Event()
    finished = threading.Event()

    def slow():
        release.wait(5)
        finished.set()
        return "late"

    timed_out = mechanics.run_with_timeout(slow, 0.05)
    release.set()
    finished.wait(5)
    outcomes["timed_ok"] = (ok.state, ok.value)
    outcomes["timed_error"] = (failed.state, type(failed.error).__name__)
    outcomes["timed_out"] = timed_out.state

    # errors_as_values converts a raised Exception into a returned value.
    def fail(value):
        raise ValueError(f"bad {value}")

    wrapped_fail = mechanics.errors_as_values(fail)
    wrapped_ok = mechanics.errors_as_values(lambda value: value * 2)
    outcomes["error_value"] = wrapped_fail(7)
    outcomes["wrapped_ok"] = wrapped_ok(21)

    # settle_result settles once and reports whether the value landed.
    settle_future = Future()
    first = mechanics.settle_result(settle_future, 5)
    second = mechanics.settle_result(settle_future, 6)
    outcomes["settle_result"] = (first, second, settle_future.result())

    # chain forwards a result, an error, and a cancellation to the target.
    source = Future()
    target = mechanics.chain(source, Future())
    source.set_result(7)

    failing_source = Future()
    failing_target = mechanics.chain(failing_source, Future())
    failing_source.set_exception(ValueError("boom"))

    cancelled_source = Future()
    cancelled_target = mechanics.chain(cancelled_source, Future())
    cancelled_source.cancel()
    outcomes["chain"] = (target.result(), type(failing_target.exception()).__name__)
    outcomes["chain_cancelled"] = cancelled_target.cancelled()

    # cancel_pending cancels only not-done futures and returns the count.
    done = _settled(1)
    already_cancelled = Future()
    already_cancelled.cancel()
    pending = [Future(), Future()]
    cancelled_count = mechanics.cancel_pending([done, already_cancelled, *pending])
    outcomes["cancel_pending"] = (
        cancelled_count,
        done.result(),
        [future.cancelled() for future in pending],
    )

    # collect rebuilds the container shape with futures resolved.
    structure = {
        "first": _settled(1),
        "pair": (_settled(2), [_settled(3), {"leaf": _settled(4)}]),
        "plain": "literal",
    }
    outcomes["collected"] = mechanics.collect(structure)

    # wait_all waits for every future and swallows recorded failures.
    failed_future = Future()
    failed_future.set_exception(ValueError("boom"))
    cancelled_future = Future()
    cancelled_future.cancel()
    late = Future()

    def settle_late():
        time.sleep(0.01)
        late.set_result("late")

    worker = threading.Thread(target=settle_late, daemon=True)
    worker.start()
    wait_return = mechanics.wait_all([failed_future, cancelled_future, late])
    worker.join(timeout=5)
    outcomes["wait_all"] = (
        wait_return,
        late.result(),
        failed_future.done(),
        cancelled_future.cancelled(),
    )

    print("run_with_timeout:", outcomes["timed_ok"], outcomes["timed_error"], outcomes["timed_out"])
    print("errors_as_values:", outcomes["error_value"], outcomes["wrapped_ok"])
    print("settle_result:   ", outcomes["settle_result"])
    print("chain:           ", outcomes["chain"], outcomes["chain_cancelled"])
    print("cancel_pending:  ", outcomes["cancel_pending"])
    print("collect:         ", outcomes["collected"])
    print("wait_all:        ", outcomes["wait_all"])
    return outcomes


if __name__ == "__main__":
    main()
