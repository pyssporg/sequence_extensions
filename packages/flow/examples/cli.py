"""CLI over the flow example functions: dispatch, printing, and exit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from packages.flow.examples import (  # noqa: E402
    campaign,
    cancel,
    gather_shapes,
    graph_members,
    inspection,
    overview,
    planning,
    policies,
    process_nodes,
    run_log,
    shared_pool,
)

EXAMPLES = (
    "overview",
    "inspection_frontier",
    "open_one_node",
    "auto_resolve_one",
    "re_inspect_override_reset",
    "export_inspection_and_values",
    "save_and_load_plan",
    "plan_validation_refusal",
    "read_only_param_refusal",
    "graph_members",
    "gather_shapes",
    "retry_example",
    "policy_override_example",
    "timeout_example",
    "failure_example",
    "fixed_clock_logs",
    "read_run_log",
    "summary_mode_log",
    "disabled_log",
    "process_workers",
    "shared_pool",
    "cancel",
    "campaign",
)


def _run(name: str, out_root: Path, workers: int | None, size: int | None) -> dict:
    out = out_root / name
    worker_kwargs = {} if workers is None else {"workers": workers}
    if name == "overview":
        return overview.overview(out, **worker_kwargs)
    if name == "inspection_frontier":
        return inspection.inspect_frontier(**worker_kwargs)
    if name == "open_one_node":
        return inspection.open_one_node(**worker_kwargs)
    if name == "auto_resolve_one":
        return inspection.auto_resolve_one(**worker_kwargs)
    if name == "re_inspect_override_reset":
        return inspection.re_inspect_override_reset(**worker_kwargs)
    if name == "export_inspection_and_values":
        return planning.export_inspection_and_values(**worker_kwargs)
    if name == "save_and_load_plan":
        return planning.save_and_load_plan(out, **worker_kwargs)
    if name == "plan_validation_refusal":
        return planning.plan_validation_refusal(**worker_kwargs)
    if name == "read_only_param_refusal":
        return planning.read_only_param_refusal(**worker_kwargs)
    if name == "graph_members":
        return graph_members.graph_members(out, **worker_kwargs)
    if name == "gather_shapes":
        return gather_shapes.gather_shapes(**worker_kwargs)
    if name == "retry_example":
        return policies.retry_example(out, **worker_kwargs)
    if name == "policy_override_example":
        return policies.policy_override_example(out, **worker_kwargs)
    if name == "timeout_example":
        return policies.timeout_example(out, **worker_kwargs)
    if name == "failure_example":
        return policies.failure_example(out, **worker_kwargs)
    if name == "fixed_clock_logs":
        return run_log.fixed_clock_logs(out, **worker_kwargs)
    if name == "read_run_log":
        return run_log.read_run_log(out, **worker_kwargs)
    if name == "summary_mode_log":
        return run_log.summary_mode_log(out, **worker_kwargs)
    if name == "disabled_log":
        return run_log.disabled_log(**worker_kwargs)
    if name == "process_workers":
        size_kwargs = {} if size is None else {"size": size}
        return process_nodes.process_workers_example(out, **worker_kwargs, **size_kwargs)
    if name == "shared_pool":
        return shared_pool.shared_pool_example(out, **worker_kwargs)
    if name == "cancel":
        return cancel.cancel_run(out, **worker_kwargs)
    if name == "campaign":
        return campaign.run_campaign(out, **worker_kwargs)
    raise ValueError(f"unknown example {name!r}; choose from {', '.join(EXAMPLES)}")


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "names",
        nargs="*",
        help="example names to run (default: all examples in order)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output root; each example writes under <out>/<name> "
        "(default: packages/flow/examples/_out)",
    )
    parser.add_argument("--workers", type=int, default=None, help="worker count override")
    parser.add_argument("--size", type=int, default=None, help="process example work size")
    args = parser.parse_args(argv)

    names = list(args.names) or list(EXAMPLES)
    unknown = [name for name in names if name not in EXAMPLES]
    if unknown:
        parser.error(f"unknown example(s): {', '.join(unknown)}")
    out_root = args.out if args.out is not None else Path(__file__).resolve().parent / "_out"
    results = {}
    for name in names:
        result = _run(name, out_root, args.workers, args.size)
        results[name] = result
        print(f"== {name} ==")
        print(json.dumps(result, indent=2, sort_keys=True, default=str))
    return results


if __name__ == "__main__":
    main()
