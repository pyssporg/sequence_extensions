"""Command-line runner for the futures example functions.

Run from the repository root::

    python packages/futures/examples/cli.py
    python packages/futures/examples/cli.py graph_futures
    python packages/futures/examples/cli.py containers --verbose
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

try:
    from . import attempts, containers, graph_futures
except ImportError:  # running as a plain script from the examples directory
    import attempts
    import containers
    import graph_futures

SECTIONS = ("graph_futures", "attempts", "containers")


def _run_graph_futures(verbose=False) -> dict:
    return {
        "diamond": graph_futures.diamond_graph(verbose=verbose),
        "chained": graph_futures.chained_future(verbose=verbose),
        "plain_future": graph_futures.plain_future_dependency(verbose=verbose),
        "error": graph_futures.node_error(verbose=verbose),
        "timeout": graph_futures.wait_timeout(verbose=verbose),
    }


def _run_attempts(verbose=False) -> dict:
    retried, retry_statuses = attempts.retry_with_on_attempt(verbose=verbose)
    timeout_retry, timeout_statuses = attempts.timeout_retry(verbose=verbose)
    guard_rejected, guard_result = attempts.guard_rejects_wait(verbose=verbose)
    pending = attempts.cancel_pending_node(verbose=verbose)
    running = attempts.cancel_running_node(verbose=verbose)
    with tempfile.TemporaryDirectory() as tmp:
        process_result, process_statuses = attempts.process_retry(
            Path(tmp) / "attempts", verbose=verbose
        )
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


def _run_containers(verbose=False) -> dict:
    return {
        "list": containers.fan_out_list(verbose=verbose),
        "dict": containers.fan_out_dict(verbose=verbose),
        "list_total": containers.aggregate_list(verbose=verbose),
        "dict_total": containers.aggregate_dict(verbose=verbose),
        "opaque": containers.containers_are_opaque(verbose=verbose),
        "unpacked": containers.unpack_returned_futures(verbose=verbose),
        "override": containers.override_container_arguments(verbose=verbose),
    }


_RUNNERS = {
    "graph_futures": _run_graph_futures,
    "attempts": _run_attempts,
    "containers": _run_containers,
}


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
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="print each example's inner-workings as it runs",
    )
    return parser


def main(argv=None) -> dict:
    args = _build_parser().parse_args(argv)
    selected = SECTIONS if args.selector == "all" else (args.selector,)
    results = {}
    for section in selected:
        print(f"[{section}]")
        results[section] = _RUNNERS[section](verbose=args.verbose)
        for key, value in results[section].items():
            print(f"{key}: {value}")
    if args.out is not None:
        args.out.write_text(json.dumps(results, indent=2, sort_keys=True, default=str))
    return results


if __name__ == "__main__":
    main()
