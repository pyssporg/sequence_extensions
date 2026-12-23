"""FlowGraph public members and occurrence metadata."""

from __future__ import annotations

from pathlib import Path

from sequence_extensions.flow import FlowExecutor

from .definitions import campaign


def graph_members(out_dir: Path, *, workers: int = 1, limit: int = 2) -> dict:
    """Read graph nodes, find by path/instance, node members, and records."""
    out_dir = Path(out_dir)
    with FlowExecutor(max_workers=workers, log=out_dir / "runs") as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit))
        flow.resolve(graph, graph._root)
        flow.enable_auto_resolve(graph, graph.find("expand"))
        snapshot = flow.resolve(graph)
        expand = graph.find("expand", path=("campaign", "expand"), instance=1)
        prepare_one = graph.find("prepare", instance=1)
        prepare_two = graph.find("prepare", instance=2)
        blocked_before = [
            (node.name, [dep.name for dep in missing]) for node, missing in graph.blocked_frontier
        ]
        node_facts = {
            "auto_resolve": prepare_one.auto_resolve,
            "children": [dependent.name for dependent in prepare_one.dependents],
            "instance": prepare_one.instance,
            "name": prepare_one.name,
            "params": prepare_one.params,
            "path": list(prepare_one.path),
            "policy": prepare_one.policy,
            "provisional": prepare_one in snapshot,
            "value": snapshot.get(prepare_one),
        }
        run = flow.run(graph)
        records = graph.records
    return {
        "graph": {
            "blocked_after_run": graph.blocked_frontier,
            "blocked_before_run": blocked_before,
            "find_by_instance": prepare_two.instance,
            "find_by_path": expand.name,
            "nodes": [node.name for node in graph.nodes],
            "partial_after_run": graph.has_unresolved_nodes,
            "partial_before_run": True,
            "record_count": len(records),
            "record_kinds": [records[0]["record"], records[-1]["record"]],
        },
        "log": str(run.log),
        "node": node_facts,
        "result": run.result,
        "status": run.status,
    }
