"""Shared test helpers for the flow test suite."""


def construct_node(flow, node, *args, plan=None, **kwargs):
    """Construct an expanded graph from a bare @node function."""
    handle = flow.lazy_root(node, *args, plan=plan, **kwargs)
    return flow.construct(handle, plan=plan, expand=True)
