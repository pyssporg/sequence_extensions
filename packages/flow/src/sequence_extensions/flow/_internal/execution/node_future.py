"""Node-owned persistent RecursiveFuture construction and configuration."""

from __future__ import annotations

from sequence_extensions.futures import RecursiveFuture

from ..node_policy import NodePolicy
from .attempt import AttemptExecution
from .process import ProcessChild


class NodeFuture:
    """Build a node occurrence's persistent future and its rebuild signature."""

    @staticmethod
    def config(node, *, process):
        policy, _sources = NodePolicy.effective(node)
        timeout = policy["timeout"]
        return (
            node._kind,
            bool(process) and node._kind != "gather",
            node._function,
            None if timeout is None else float(timeout),
            int(policy["retries"]),
            float(policy["retry_delay_seconds"]),
            bool(policy["save_payloads"]),
        )

    @staticmethod
    def function(node, *, process):
        if node._kind == "gather":
            return AttemptExecution.collect_unwrapped, False
        if process:
            return ProcessChild.run_child_attempt, True
        return node._execute_future_body, False

    @staticmethod
    def build(node, *, process, args=(), kwargs=None):
        policy, _sources = NodePolicy.effective(node)
        function, process_flag = NodeFuture.function(node, process=process)
        future = RecursiveFuture(
            function,
            *args,
            process=process_flag,
            timeout=policy["timeout"],
            retries=int(policy["retries"]),
            retry_delay=float(policy["retry_delay_seconds"]),
            on_attempt=node._record_future_attempt,
            guard=AttemptExecution.deadlock_guard,
            **(kwargs or {}),
        )
        future.set_name(node.name)
        node._future = future
        node._future_config = NodeFuture.config(node, process=process_flag)
        return future
