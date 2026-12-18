"""Assemble one node attempt record from already-resolved flow facts."""

from __future__ import annotations

from .records import Records


class AttemptRecording:
    """Assemble one node attempt record from resolved policy and attempt facts."""

    @staticmethod
    def attempt_record(
        *,
        run_id,
        node,
        path,
        instance,
        attempt,
        parent_attempt,
        status,
        policy,
        policy_sources,
        dependencies,
        args,
        kwargs,
        started,
        ended,
        duration_ms,
        worker,
        value=None,
        error=None,
        summary=False,
    ):
        return Records.node_record(
            run_id=run_id,
            node=node,
            path=path,
            instance=instance,
            attempt=attempt,
            parent_attempt=parent_attempt,
            status=status,
            dependencies=dependencies,
            policy=Records.policy_fields(
                retries=policy["retries"],
                retry_delay_seconds=policy["retry_delay_seconds"],
                timeout=policy["timeout"],
                save_payloads=policy["save_payloads"],
                sources=policy_sources,
            ),
            args=args,
            kwargs=kwargs,
            started=started,
            ended=ended,
            duration_ms=duration_ms,
            worker=worker,
            value=value,
            error=error,
            summary=summary,
        )
