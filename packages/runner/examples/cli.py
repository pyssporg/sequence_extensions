"""Command-line entry point for the runner examples.

Run from the workspace root::

    python packages/runner/examples/cli.py
    python packages/runner/examples/cli.py --project-dir DIR --plan FILE --log-dir DIR

With no arguments it runs the headless demo against ``examples/flow_runner``
and writes scratch under that directory's gitignored ``_out/``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EXAMPLES_DIR = Path(__file__).resolve().parent
if str(EXAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(EXAMPLES_DIR))

from flow_runner import headless_demo  # noqa: E402

DEFAULT_PROJECT_DIR = EXAMPLES_DIR / "flow_runner"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a runner example.")
    parser.add_argument(
        "command",
        nargs="?",
        choices=("headless-demo",),
        default="headless-demo",
        help="example to run (default: headless-demo)",
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=DEFAULT_PROJECT_DIR,
        help="example project directory holding flows.py and plan.json",
    )
    parser.add_argument(
        "--plan",
        type=Path,
        help="flow-plan/4 document (default: PROJECT_DIR/plan.json)",
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        help="run-log directory (default: PROJECT_DIR/_out/runs)",
    )
    return parser.parse_args(argv)


def _shown(path: Path, base: Path) -> str:
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def print_demo(summary: dict, project_dir: Path) -> None:
    print(f"flow: {summary['flow_name']}")
    print(f"plan schema: {summary['plan_schema']}")
    print(f"plan nodes: {summary['plan_nodes']}")
    print(f"plan_only run: {summary['plan_only_run']}")
    print(f"run status: {summary['status']}")
    print(f"result: {json.dumps(summary['result'], sort_keys=True)}")
    print(f"log: {_shown(Path(summary['log']), project_dir)}")
    print(f"projection keys: {', '.join(summary['projection_keys'])}")


def run_headless_demo(args: argparse.Namespace) -> dict:
    project_dir = args.project_dir
    plan_path = args.plan if args.plan is not None else project_dir / "plan.json"
    log_dir = args.log_dir if args.log_dir is not None else project_dir / "_out" / "runs"
    summary = headless_demo.run_demo(project_dir, plan_path, log_dir)
    print_demo(summary, project_dir)
    return summary


def main(argv: list[str] | None = None) -> dict:
    args = parse_args(argv)
    if args.command == "headless-demo":
        return run_headless_demo(args)
    raise ValueError(f"unknown example: {args.command}")


if __name__ == "__main__":
    result = main()
    raise SystemExit(0 if result else 1)
