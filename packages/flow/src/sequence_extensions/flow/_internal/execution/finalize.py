"""Finalize a run: node values/errors, resolved outcomes, records, failure paths."""

from __future__ import annotations

import concurrent.futures
import time

from sequence_extensions.flow._internal.normalise import normalise_exception

from ..recording.records import Records
from .attempt import AttemptRecords
from .outcome import ChildFailure, ChildResult


class Finalize:
    """Finalize a run's values, errors, records, and failure paths."""

    @staticmethod
    def _resolved(pass_, node):
        getter = getattr(pass_, "resolved_for", None)
        if callable(getter):
            return getter(node)
        resolved = getattr(pass_, "resolved", None)
        if isinstance(resolved, dict):
            return resolved.get(node)
        return None

    @staticmethod
    def _origin_error(origin):
        error = origin.error
        if isinstance(error, ChildFailure):
            return error.error
        return normalise_exception(error)

    @staticmethod
    def dependency_error_for_node(node, pass_):
        """Nearest failed argument dependency's exception behind ``node``."""
        resolved = Finalize._resolved(pass_, node)
        origin = (
            resolved.origin
            if resolved is not None and resolved.status == "cancelled"
            else None
        )
        if origin is not None:
            return Finalize._origin_error(origin)
        pending = list(node.argument_deps())
        seen = set()
        while pending:
            dep = pending.pop(0)
            if id(dep) in seen:
                continue
            seen.add(id(dep))
            if dep._kind == "gather":
                pending.extend(dep.argument_deps())
                continue
            if dep in pass_.final_errors:
                return pass_.final_errors[dep]
            dep_resolved = Finalize._resolved(pass_, dep)
            dep_origin = (
                dep_resolved.origin
                if dep_resolved is not None and dep_resolved.status == "cancelled"
                else None
            )
            if dep_origin is not None:
                return Finalize._origin_error(dep_origin)
            if dep._error is not None:
                return dep._error
            if dep_resolved is not None:
                if dep_resolved.status == "cancelled":
                    pending.extend(dep.argument_deps())
                    continue
                if dep_resolved.status == "ok":
                    continue
                if dep_resolved.status == "error":
                    error = dep_resolved.error
                    if isinstance(error, ChildFailure):
                        return error.error
                    return normalise_exception(error)
            elif not dep._has_value:
                pending.extend(dep.argument_deps())
        return None

    @staticmethod
    def returned_dependency_error(node, pass_):
        """Failure behind a returned flow-node future, when it was cancelled."""
        refs = getattr(node, "_return_refs", ())
        for ref in refs:
            error = pass_.final_errors.get(ref)
            if error is not None:
                return error
            ref_resolved = Finalize._resolved(pass_, ref)
            origin = (
                ref_resolved.origin
                if ref_resolved is not None and ref_resolved.status == "cancelled"
                else None
            )
            if origin is not None:
                return Finalize._origin_error(origin)
            error = Finalize.dependency_error_for_node(ref, pass_)
            if error is not None:
                return error
        for ref in refs:
            ref_resolved = Finalize._resolved(pass_, ref)
            if ref_resolved is not None and ref_resolved.status == "error":
                error = ref_resolved.error
                if isinstance(error, ChildFailure):
                    return error.error
                return normalise_exception(error)
        return None

    @staticmethod
    def finalize_pending(node, pass_, resolved, group):
        pending = group.pending
        state = pending.state
        if state is None:
            if resolved is None or resolved.status != "ok":
                return
            result = resolved.value
            if not isinstance(result, ChildResult):
                return
            for rec in (*result.records, result.draft):
                if rec.get("attempt") == 0:
                    rec = AttemptRecords.patch_child_record(rec, node, pending.attempt)
                else:
                    rec = dict(rec)
                group.entries.append(rec)
            return
        attempt = state.attempt
        if state.timed_out:
            timeout = state.timeout_value
            error = TimeoutError(f"attempt {attempt} exceeded {timeout} s")
            pass_.final_errors[node] = error
            ended = state.ended or Records.utcnow()
            clock_end = state.clock_end if state.clock_end is not None else time.perf_counter()
            group.entries.append(
                AttemptRecords.pending_node_record(
                    pass_.ctx,
                    node,
                    state,
                    status="timeout",
                    value=None,
                    error=error,
                    ended=ended,
                    duration_ms=int((clock_end - state.clock) * 1000),
                )
            )
            return
        if resolved is None:
            return
        value = None
        exc = None
        if resolved.status == "ok":
            value = ChildResult.unwrap(resolved.value)
        elif resolved.status == "error":
            exc = resolved.error
        else:
            exc = concurrent.futures.CancelledError()
        if exc is None:
            group.entries.append(
                AttemptRecords.pending_node_record(
                    pass_.ctx,
                    node,
                    state,
                    status="ok",
                    value=value,
                    error=None,
                    ended=Records.utcnow(),
                    duration_ms=int((time.perf_counter() - state.clock) * 1000),
                )
            )
            return
        cause = None
        if resolved.status == "cancelled" and resolved.origin is not None:
            cause = resolved.origin.error
        if cause is None:
            cause = Finalize.dependency_error_for_node(node, pass_)
        if cause is None and isinstance(exc, concurrent.futures.CancelledError):
            cause = Finalize.returned_dependency_error(node, pass_)
        if (
            cause is None
            and isinstance(exc, concurrent.futures.CancelledError)
            and pass_.ctx.cancelled.is_set()
        ):
            group.entries.append(
                AttemptRecords.pending_node_record(
                    pass_.ctx,
                    node,
                    state,
                    status="cancelled",
                    value=None,
                    error=None,
                    ended=Records.utcnow(),
                    duration_ms=int((time.perf_counter() - state.clock) * 1000),
                )
            )
            return
        error = cause or exc
        if isinstance(error, ChildFailure):
            error = error.error
        error = normalise_exception(error)
        pass_.final_errors[node] = error
        group.entries.append(
            AttemptRecords.pending_node_record(
                pass_.ctx,
                node,
                state,
                status="error",
                value=None,
                error=error,
                ended=Records.utcnow(),
                duration_ms=int((time.perf_counter() - state.clock) * 1000),
            )
        )

    @staticmethod
    def finalize_run(graph, pass_, *, run_failed=False):
        for node in sorted(graph.nodes, key=lambda node: -len(node.path)):
            if node._kind == "gather":
                future = pass_.futures.get(node)
                if future is not None:
                    resolved = Finalize._resolved(pass_, node)
                    if resolved is not None and resolved.status == "ok":
                        try:
                            value = ChildResult.unwrap(resolved.value)
                        except BaseException:
                            pass
                        else:
                            node.set_value(value, provisional=False)
                    elif resolved is not None and resolved.status == "error":
                        node._error = normalise_exception(resolved.error)
                continue
            future = pass_.futures.get(node)
            if future is None:
                continue
            resolved = Finalize._resolved(pass_, node)
            if resolved is None:
                continue
            group = pass_.groups.get(node)
            if group is not None and group.pending is not None:
                Finalize.finalize_pending(node, pass_, resolved, group)
            if resolved.status == "ok":
                try:
                    value = ChildResult.unwrap(resolved.value)
                except BaseException:
                    pass
                else:
                    if node not in pass_.final_errors:
                        node.set_value(value, provisional=False)
            elif resolved.status == "error":
                exc = resolved.error
                if isinstance(exc, ChildFailure):
                    exc = exc.error
                pass_.final_errors.setdefault(node, normalise_exception(exc))
            if node in pass_.final_errors:
                node._error = pass_.final_errors[node]
                if node._has_value:
                    node.clear_value()

        root = graph._root
        root_future = pass_.futures.get(root)
        result_value = None
        error = None
        if root_future is not None:
            resolved = Finalize._resolved(pass_, root)
            if resolved is None:
                root.set_value(result_value, provisional=False)
            elif resolved.status == "cancelled":
                if not pass_.ctx.cancelled.is_set():
                    cause = Finalize.dependency_error_for_node(root, pass_)
                    if cause is None:
                        cause = Finalize.returned_dependency_error(root, pass_)
                    error = cause or concurrent.futures.CancelledError()
            elif resolved.status == "error":
                exc = resolved.error
                if isinstance(exc, ChildFailure):
                    exc = exc.error
                exc = normalise_exception(exc)
                if isinstance(exc, concurrent.futures.CancelledError):
                    cause = Finalize.dependency_error_for_node(root, pass_)
                    if cause is None and root in pass_.final_errors:
                        cause = pass_.final_errors[root]
                    exc = cause or exc
                error = exc
            else:
                try:
                    result_value = ChildResult.unwrap(resolved.value)
                except BaseException as exc:
                    error = normalise_exception(exc)
            if root in pass_.final_errors:
                error = pass_.final_errors[root]
            if error is not None:
                root._error = error
                if root._has_value:
                    root.clear_value()
            else:
                root.set_value(result_value, provisional=False)
        if pass_.ctx.cancelled.is_set():
            error = None
        return result_value, error

    @staticmethod
    def ordered_node_records(graph, pass_, *, run_failed):
        lines = []
        ordered_nodes = [
            node
            for _index, node in sorted(
                enumerate(pass_.groups),
                key=lambda pair: (-len(pair[1].path), pair[0]),
            )
        ]
        for node in ordered_nodes:
            group = pass_.groups[node]
            entries = sorted(group.entries, key=lambda rec: rec.get("attempt", 0))
            lines.extend(entries)
        for node in graph.nodes:
            if node._kind == "gather":
                continue
            group = pass_.groups.get(node)
            if group is not None and group.entries:
                continue
            dispatch_error = getattr(pass_, "dispatch_errors", {}).get(node)
            if dispatch_error is not None:
                lines.append(
                    Records.skipped_record(
                        run_id=pass_.ctx.run_id,
                        node=node.name,
                        path=node.path,
                        instance=node.instance,
                        parent_attempt=node._parent_attempt,
                        reason="dispatch failed",
                        dependencies=AttemptRecords.dependency_identities_for_log(node),
                        error=normalise_exception(dispatch_error),
                    )
                )
                continue
            future = pass_.futures.get(node)
            resolved = Finalize._resolved(pass_, node) if future is not None else None
            if resolved is not None and resolved.status == "ok":
                continue
            if resolved is not None and resolved.status == "cancelled":
                cause = Finalize.dependency_error_for_node(node, pass_)
                if cause is not None:
                    reason, err = "dependency failed", cause
                elif pass_.ctx.cancelled.is_set():
                    reason, err = "cancelled", None
                elif run_failed:
                    reason, err = "cancelled (run failed)", None
                else:
                    reason, err = "cancelled", None
            elif resolved is not None and resolved.status == "error":
                exc = resolved.error
                if isinstance(exc, ChildFailure):
                    exc = exc.error
                reason, err = "dispatch failed", normalise_exception(exc)
            else:
                if pass_.ctx.cancelled.is_set():
                    reason, err = "cancelled", None
                elif run_failed:
                    reason, err = "cancelled (run failed)", None
                else:
                    reason, err = "pending at run end", None
            lines.append(
                Records.skipped_record(
                    run_id=pass_.ctx.run_id,
                    node=node.name,
                    path=node.path,
                    instance=node.instance,
                    parent_attempt=node._parent_attempt,
                    reason=reason,
                    dependencies=AttemptRecords.dependency_identities_for_log(node),
                    error=err,
                )
            )
        if pass_.ctx.runlog is None:
            for record in lines:
                policy = record.get("policy")
                if (
                    record.get("record") == "node"
                    and isinstance(policy, dict)
                    and policy.get("save_payloads") is True
                ):
                    raise RuntimeError(
                        "save_payloads=True requires an executor run log; "
                        "set FlowExecutor(log=...) or disable save_payloads"
                    )
        return lines

    @staticmethod
    def failed_node_paths(graph, pass_):
        out = set()
        for node in graph.nodes:
            if node is graph._root or node._kind == "gather":
                continue
            future = pass_.futures.get(node)
            resolved = Finalize._resolved(pass_, node) if future is not None else None
            if resolved is not None:
                if resolved.status == "cancelled":
                    if not pass_.ctx.cancelled.is_set():
                        cause = Finalize.dependency_error_for_node(node, pass_)
                        if cause is not None:
                            out.add(tuple(node.path))
                    continue
                if resolved.status == "error":
                    out.add(tuple(node.path))
            if node in pass_.final_errors:
                out.add(tuple(node.path))
            if node in getattr(pass_, "dispatch_errors", {}):
                out.add(tuple(node.path))
        return tuple(sorted(out))
