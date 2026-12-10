"""Flow package contracts: public surface."""


# ---------------------------------------------------------------- #
# flow public surface
# ---------------------------------------------------------------- #
def test_flow_public_surface_pinned():
    # contract: the public `flow` surface is fixed.  Changing __all__ is a
    # deliberate, reviewed decision — not an incidental import-side effect.
    import sequence_extensions.flow as flow

    assert flow.__all__ == [
        "DEFAULT_LOG_DIR",
        "DEFAULT_MAX_WORKERS",
        "DIFF_EXCLUDE",
        "FlowFuture",
        "FlowOutcome",
        "NodeFunction",
        "NodeIdentity",
        "NodePolicy",
        "NodeTimeoutError",
        "ProcessDispatchError",
        "ProcessGraphPool",
        "Run",
        "RunContext",
        "RunLog",
        "RunOptions",
        "SCHEMA_VERSION",
        "UNSET",
        "apply_override",
        "current_run",
        "execute_flow",
        "execute_plan",
        "gather",
        "jsonable",
        "node",
        "node_key",
        "plan_document",
        "plan_manifest",
        "plan_schema",
        "validate_node_policy",
    ]
    # every exported name is actually bound on the package
    for name in flow.__all__:
        assert getattr(flow, name) is not None
