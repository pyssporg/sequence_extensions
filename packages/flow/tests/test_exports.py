"""Flow package public surface: exactly the seven IMP-040 names."""


def test_flow_public_surface_pinned():
    import sequence_extensions.flow as flow

    assert flow.__all__ == [
        "node",
        "gather",
        "FlowGraph",
        "FlowNode",
        "FlowExecutor",
        "Run",
        "RunLog",
    ]
    for name in flow.__all__:
        assert getattr(flow, name) is not None


def test_old_public_names_are_gone():
    import sequence_extensions.flow as flow

    for name in (
        "execute_flow",
        "plan_document",
        "apply_override",
        "execute_plan",
        "diff_plans",
        "plan_manifest",
        "RunOptions",
        "NodePolicy",
        "NodeIdentity",
        "FlowFuture",
        "FlowOutcome",
        "ProcessGraphPool",
        "ProcessDispatchError",
        "NodeTimeoutError",
        "plan_schema",
        "jsonable",
    ):
        assert not hasattr(flow, name), name


def test_runlog_has_no_comparison_member():
    from sequence_extensions.flow import RunLog

    assert not hasattr(RunLog, "diff")
