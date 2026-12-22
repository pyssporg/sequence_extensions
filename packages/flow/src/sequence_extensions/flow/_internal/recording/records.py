"""Run-log record construction — the one place record shapes live.

Every writer (run boundary, attempt loop, settle phase) builds records
through these functions, so schema fields, their order, and the jsonable
policy stay in one place.  Writers decide *when* to record; this module
decides *what* a record looks like.

Run and record identity — the clock, safe names, and run ids — lives
here too: one source for values stamped into the log, so the run boundary
and the attempt loop cannot drift on timestamp format or id shape.
"""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime

from .serialize import Serialize


class Records:
    """Constructors for every run-log record shape and shared field."""

    @staticmethod
    def utcnow() -> str:
        """Current UTC instant as an ISO 8601 string (log timestamp format)."""
        return datetime.now(UTC).isoformat()

    @staticmethod
    def safe_name(name: str) -> str:
        """A file-name-safe form of a node name (never empty)."""
        return re.sub(r"[^A-Za-z0-9_.-]+", "-", name).strip("-") or "node"

    @staticmethod
    def new_run_id(name: str, *, fixed: bool) -> str:
        """A run id: ``<name>-<UTC stamp>-<short uuid>``, or ``<name>-fixed``.

        ``fixed=True`` pins the id for reference-mode logs (one file per node
        name); the caller enforces exclusivity.
        """
        safe = Records.safe_name(name)
        if fixed:
            return f"{safe}-fixed"
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
        return f"{safe}-{stamp}-{uuid.uuid4().hex[:8]}"

    @staticmethod
    def error_field(error: BaseException) -> dict:
        """The ``error`` field shared by node, skip, and run_end records."""
        return {"type": type(error).__qualname__, "message": str(error)}

    @staticmethod
    def arguments_fields(args, kwargs, *, summary: bool) -> dict:
        """The ``args`` / ``kwargs`` fields, converted under the log policy."""
        return {
            "args": [Serialize.jsonable(a, summary=summary) for a in args],
            "kwargs": {k: Serialize.jsonable(v, summary=summary) for k, v in kwargs.items()},
        }

    @staticmethod
    def identity_fields(identity) -> dict:
        """The canonical identity of one node occurrence, as JSON fields.

        ``instance`` is the 1-based occurrence among submissions sharing
        ``(name, path)`` in submission order.  A dependency reference uses the same
        shape, so a reader can join it to a node record without a second identity
        scheme.
        """
        return {
            "node": identity.name,
            "path": list(identity.path),
            "instance": int(identity.instance),
        }

    @staticmethod
    def dependency_fields(identities) -> list:
        """Upstream producers, deduplicated and ordered by identity.

        Ordering is by ``(path, instance)``, never by submission or completion
        order: the dependency set is the execution fact, not the order in which
        arguments happen to mention it.
        """
        unique = {
            (tuple(identity.path), int(identity.instance)): identity for identity in identities
        }
        return [Records.identity_fields(unique[key]) for key in sorted(unique)]

    @staticmethod
    def policy_fields(
        *, retries, retry_delay_seconds, timeout, save_payloads, sources
    ) -> dict:
        """The effective node policy of one attempt and where each field came from.

        ``sources`` maps ``retries`` / ``retry_delay_seconds`` / ``timeout`` /
        ``save_payloads`` to ``code`` (override), ``plan``, ``node`` (explicit
        ``@node`` keyword), or ``builtin``.
        """
        return {
            "retries": int(retries),
            "retry_delay_seconds": float(retry_delay_seconds),
            "timeout": None if timeout is None else float(timeout),
            "save_payloads": bool(save_payloads),
            "source": {
                field: str(sources[field])
                for field in (
                    "retries",
                    "retry_delay_seconds",
                    "timeout",
                    "save_payloads",
                )
            },
        }

    @staticmethod
    def run_start_record(*, run_id, node, attempt, started, version, args, kwargs, summary) -> dict:
        """The ``run_start`` bookend record."""
        return {
            "record": "run_start",
            "run_id": run_id,
            "node": node,
            "attempt": attempt,
            "started": started,
            "version": version,
            **Records.arguments_fields(args, kwargs, summary=summary),
        }

    @staticmethod
    def run_end_record(
        *,
        run_id,
        status,
        ended,
        duration_ms,
        failed_nodes=(),
        result=None,
        error=None,
        summary=False,
    ) -> dict:
        """The ``run_end`` bookend record for an ok, error, or cancelled run."""
        record = {
            "record": "run_end",
            "run_id": run_id,
            "status": status,
            "ended": ended,
            "duration_ms": duration_ms,
        }
        if failed_nodes:
            record["failed_nodes"] = [list(path) for path in failed_nodes]
        if status == "ok":
            record["result"] = Serialize.jsonable(result, summary=summary)
        elif error is not None:
            record["error"] = Records.error_field(error)
        return record

    @staticmethod
    def node_record(
        *,
        run_id,
        node,
        path,
        instance,
        attempt,
        parent_attempt,
        status,
        args,
        kwargs,
        started,
        ended,
        duration_ms,
        worker,
        dependencies=(),
        policy=None,
        value=None,
        error=None,
        summary=False,
    ) -> dict:
        """One executed attempt: ``status`` is ``ok``, ``error``, or ``timeout``.

        Carries the occurrence ``instance``, the upstream producer identities the
        attempt waited on, and the effective retry/backoff/timeout policy with its
        per-field source.
        """
        record = {
            "record": "node",
            "run_id": run_id,
            "node": node,
            "path": list(path),
            "instance": instance,
            "attempt": attempt,
            "parent_attempt": parent_attempt,
            "status": status,
            "dependencies": Records.dependency_fields(dependencies),
            "policy": policy,
            **Records.arguments_fields(args, kwargs, summary=summary),
            "start": started,
            "end": ended,
            "duration_ms": duration_ms,
            "worker": worker,
        }
        if status == "ok":
            record["result"] = Serialize.jsonable(value, summary=summary)
        elif error is not None:
            record["error"] = Records.error_field(error)
        return record

    @staticmethod
    def skipped_record(
        *, run_id, node, path, instance, parent_attempt, reason, dependencies=(), error=None
    ) -> dict:
        """A node that never executed (``attempt`` 0) and why.

        A skip carries its occurrence identity and the upstream producers it
        would have waited on, so the dependency graph stays reconstructable even
        when a dependency failed.
        """
        record = {
            "record": "node",
            "run_id": run_id,
            "node": node,
            "path": list(path),
            "instance": instance,
            "attempt": 0,
            "parent_attempt": parent_attempt,
            "status": "skipped",
            "dependencies": Records.dependency_fields(dependencies),
            "reason": reason,
        }
        if error is not None:
            record["error"] = Records.error_field(error)
        return record
