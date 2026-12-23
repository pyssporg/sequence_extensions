"""Shared test helpers for the flow test suite."""


def construct_node(flow, node, *args, plan=None, **kwargs):
    """Construct an expanded graph from a bare @node function."""
    handle = flow.lazy_root(node, *args, plan=plan, **kwargs)
    graph = flow.construct(handle, plan=plan, expand=True)
    if not graph._root._structural_expanded:
        root = graph._root
        flow._expand_construct_root(graph, root, root._function, root._call_args, root._call_kwargs)
    return graph
