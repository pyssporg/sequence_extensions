"""Command-line runner for the futures example functions.

Run from the repository root::

    python packages/futures/examples/cli.py
    python packages/futures/examples/cli.py graph_futures
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

try:
    from . import attempts, graph_futures, mechanics
except ImportError:  # running as a plain script from the examples directory
    import attempts
    import graph_futures
    import mechanics

SECTIONS = ("graph_futures", "attempts", "mechanics")


def _run_graph_futures() -> dict:
    return {
        "diamond": graph_futures.diamond_graph(),
        "chained": graph_futures.chained_future(),
        "plain_future": graph_futures.plain_future_dependency(),
        "error": graph_futures.node_error(),
        "timeout": graph_futures.wait_timeout(),
    }


def _run_attempts() -> dict:
    retried, retry_statuses = attempts.retry_with_on_attempt()
    timeout_retry, timeout_statuses = attempts.timeout_retry()
    guard_rejected, guard_result = attempts.guard_rejects_wait()
    pending = attempts.cancel_pending_node()
    running = attempts.cancel_running_node()
    with tempfile.TemporaryDirectory() as tmp:
        process_result, process_statuses = attempts.process_retry(Path(tmp) / "attempts")
    return {
        "retried": retried,
        "retry_statuses": retry_statuses,
        "timeout_retry": timeout_retry,
        "timeout_statuses": timeout_statuses,
        "guard_rejected": guard_rejected,
        "guard_result": guard_result,
        **pending,
        **running,
        "process_retry": process_result,
        "process_statuses": process_statuses,
    }


def _run_mechanics() -> dict:
    return {
        **mechanics.run_with_timeout_states(),
        **mechanics.errors_as_values_results(),
        "settle_result": mechanics.settle_result_once(),
        **mechanics.forward_settlement_outcomes(),
        "cancel_pending": mechanics.cancel_pending_count(),
        "resolve_containers": mechanics.resolve_containers_structure(),
        "wait_all_ignoring_errors": mechanics.wait_all_ignoring_errors_settles(),
    }


_RUNNERS = {
    "graph_futures": _run_graph_futures,
    "attempts": _run_attempts,
    "mechanics": _run_mechanics,
}


def _print_results(results: dict) -> None:
    for section, values in results.items():
        print(f"[{section}]")
        for key, value in values.items():
            print(f"{key}: {value}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the futures examples.")
    parser.add_argument(
        "selector",
        nargs="?",
        choices=("all", *SECTIONS),
        default="all",
        help="example module to run (default: all)",
    )
    parser.add_argument("--out", type=Path, help="optional JSON file for the results")
    return parser


def main(argv=None) -> dict:
    args = _build_parser().parse_args(argv)
    selected = SECTIONS if args.selector == "all" else (args.selector,)
    results = {section: _RUNNERS[section]() for section in selected}
    _print_results(results)
    if args.out is not None:
        args.out.write_text(json.dumps(results, indent=2, sort_keys=True, default=str))
    return results


if __name__ == "__main__":
    main()
