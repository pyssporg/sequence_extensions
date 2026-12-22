"""Inspection helpers for the imaginary flow's selective resolution surface."""

from __future__ import annotations

import json
from pathlib import Path

from flows import inspect_pipeline

from sequence_extensions.flow import FlowExecutor


def _branch_count(graph) -> int:
    return sum(1 for node in graph.nodes if node.name == "simulate")


def selective_expansion(
    *,
    raw_path: Path = Path("data/raw_measurements.csv"),
    out_dir: Path = Path("_out"),
    simulations: int = 2,
    workers: int = 1,
) -> dict:
    """Resolve only the auto-resolving frontier and report the expanded graph."""
    flow = FlowExecutor(max_workers=workers, log=None)
    try:
        graph = flow.construct(
            flow.lazy_root(
                inspect_pipeline,
                raw_path=raw_path,
                out_dir=out_dir,
                simulations=simulations,
            ),
            expand=True,
        )
        root = graph.find("inspect_pipeline")
        initial_nodes = [node.name for node in graph.nodes if node is not root]
        snapshot = flow.resolve(graph)
        prepare = graph.find("prepare_data")
        return {
            "initial_nodes": initial_nodes,
            "auto_resolve": graph.find("expand_branches").auto_resolve,
            "expanded_branches": _branch_count(graph),
            "expanded_node_count": sum(1 for node in graph.nodes if node is not root),
            "prepare_value": snapshot.get(prepare),
        }
    finally:
        flow.close_owned_pool()


def override_and_resolve(
    *,
    raw_path: Path = Path("data/raw_measurements.csv"),
    out_dir: Path = Path("_out"),
    simulations: int = 2,
    expanded_simulations: int = 3,
    branch_gain: float = 0.5,
    workers: int = 1,
) -> dict:
    """Override the expander, resolve it, then resolve one branch occurrence."""
    flow = FlowExecutor(max_workers=workers, log=None)
    try:
        graph = flow.construct(
            flow.lazy_root(
                inspect_pipeline,
                raw_path=raw_path,
                out_dir=out_dir,
                simulations=simulations,
            ),
            expand=True,
        )
        expand = graph.find("expand_branches")
        flow.resolve(graph)
        initial_branches = _branch_count(graph)

        flow.override(graph, expand, params={"simulations": expanded_simulations})
        flow.resolve(graph)
        override_branches = _branch_count(graph)

        target = graph.find("simulate", instance=1)
        flow.override(graph, target, params={"gain": branch_gain})
        snapshot = flow.resolve(graph, target)

        simulation = json.loads(
            (Path(out_dir) / "simulation_0" / "simulation.json").read_text(encoding="utf-8")
        )
        unresolved = graph.find("simulate", instance=2)
        return {
            "initial_branches": initial_branches,
            "override_branches": override_branches,
            "branch_gain": simulation["model"]["gain"],
            "branch_provisional": target in snapshot,
            "unresolved_branch_value": snapshot.get(unresolved),
        }
    finally:
        flow.close_owned_pool()
