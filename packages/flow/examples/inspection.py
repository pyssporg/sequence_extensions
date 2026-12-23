"""Inspection frontier, one-node resolve, re-inspection, and auto_resolve."""

from __future__ import annotations

from sequence_extensions.flow import FlowExecutor

from .definitions import campaign, campaign_auto


def inspect_frontier(*, workers: int = 1, limit: int = 2) -> dict:
    """Resolve the marked frontier before any run log exists."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit))
        flow.resolve(graph, graph._root)
        flow.enable_auto_resolve(graph, graph.find("expand"))
        snapshot = flow.resolve(graph)
        prepare = graph.find("prepare", instance=1)
        blocked = [
            (node.name, [dep.name for dep in missing]) for node, missing in graph.blocked_frontier
        ]
        return {
            "blocked": blocked,
            "evaluate_blocked": any(name == "evaluate" for name, _ in blocked),
            "partial": graph.has_unresolved_nodes,
            "prepare_provisional": prepare in snapshot,
            "prepare_value": snapshot.get(prepare),
            "train_values": [snapshot.get(node) for node in graph.nodes if node.name == "train"],
        }


def open_one_node(*, workers: int = 1, limit: int = 2) -> dict:
    """Resolve one chosen node while the rest of the work stays unexecuted."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit))
        flow.resolve(graph, graph._root)
        flow.enable_auto_resolve(graph, graph.find("expand"))
        flow.resolve(graph)
        train_one = graph.find("train", instance=1)
        train_two = graph.find("train", instance=2)
        snapshot = flow.resolve(graph, train_one)
        blocked = [
            (node.name, [dep.name for dep in missing]) for node, missing in graph.blocked_frontier
        ]
        return {
            "evaluate_blocked": any(name == "evaluate" for name, _ in blocked),
            "train_one_provisional": train_one in snapshot,
            "train_one_value": snapshot.get(train_one),
            "train_two_value": snapshot.get(train_two),
        }


def auto_resolve_one(*, workers: int = 1, limit: int = 2) -> dict:
    """Mark only one occurrence with enable_auto_resolve and resolve it."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign, limit))
        flow.resolve(graph, graph._root)
        flow.enable_auto_resolve(graph, graph.find("expand"))
        flow.resolve(graph)
        train_one = graph.find("train", instance=1)
        train_two = graph.find("train", instance=2)
        flow.enable_auto_resolve(graph, train_one)
        snapshot = flow.resolve(graph)
        return {
            "train_one_auto_resolve": train_one.auto_resolve,
            "train_one_value": snapshot.get(train_one),
            "train_two_auto_resolve": train_two.auto_resolve,
            "train_two_value": snapshot.get(train_two),
        }


def re_inspect_override_reset(
    *,
    workers: int = 1,
    limit: int = 2,
    new_limit: int = 3,
) -> dict:
    """Override the fan-out limit, resolve new children, then reset_overrides."""
    with FlowExecutor(max_workers=workers, log=None) as flow:
        graph = flow.construct(flow.lazy_root(campaign_auto, limit), expand=True)
        flow.resolve(graph)
        initial_trains = len([node for node in graph.nodes if node.name == "train"])
        expand = graph.find("expand")
        flow.override(graph, None, params={"limit": new_limit})
        flow.resolve(graph, expand)
        flow.resolve(graph)
        override_trains = len([node for node in graph.nodes if node.name == "train"])
        override_limit = graph._root.params["limit"]
        flow.reset_overrides(graph, None)
        flow.resolve(graph, expand)
        flow.resolve(graph)
        reset_trains = len([node for node in graph.nodes if node.name == "train"])
        reset_limit = graph._root.params["limit"]
        return {
            "auto_resolve": expand.auto_resolve,
            "initial_trains": initial_trains,
            "override_limit": override_limit,
            "override_trains": override_trains,
            "reset_limit": reset_limit,
            "reset_trains": reset_trains,
        }
