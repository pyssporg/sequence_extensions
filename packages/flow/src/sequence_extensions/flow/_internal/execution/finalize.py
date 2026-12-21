"""Finalize a run: node values/errors, returned futures, records, and failure paths."""

from __future__ import annotations

import concurrent.futures
import time

from sequence_extensions.flow._internal.normalise import normalise_exception
from sequence_extensions.futures import RecursiveFuture

from ..recording.records import Records
from .attempt import AttemptRecords
from .outcome import ChildFailure, ChildResult


class Finalize:
    """Finalize a run's values, errors, records, and failure paths."""

    @staticmethod
    def _completion(pass_, node):
        return pass_.completion_for(node)

    @staticmethod
    def dependency_error_for_node(node, pass_):
        """Nearest failed argument dependency's exception behind ``node``."""
        future = getattr(node, "_future", None)
        origin = getattr(future, "failure_origin", None) if future is not None else None
        if origin is not None:
            error = origin.error
            if isinstance(error, ChildFailure):
                return error.error
            return normalise_exception(error)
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
            dep_future = getattr(dep, "_future", None)
            dep_origin = (
                getattr(dep_future, "failure_origin", None)
                if dep_future is not None
                else None
            )
            if dep_origin is not None:
                error = dep_origin.error
                if isinstance(error, ChildFailure):
                    return error.error
                return normalise_exception(error)
            if dep._error is not None:
                return dep._error
            if (
                dep_future is not None
                and pass_.futures.get(dep) is not None
                and hasattr(pass_, "completion_for")
            ):
                inner = Finalize._completion(pass_, dep)
                if inner is None:
                    continue
                if inner.cancelled():
                    pending.extend(dep.argument_deps())
                    continue
                if not inner.done():
                    continue
                exc = inner.exception()
                if exc is not None:
                    if isinstance(exc, ChildFailure):
                        return exc.error
                    return normalise_exception(exc)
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
            ref_future = getattr(ref, "_future", None)
            origin = (
                getattr(ref_future, "failure_origin", None)
                if ref_future is not None
                else None
            )
            if origin is not None:
                err = origin.error
                if isinstance(err, ChildFailure):
                    return err.error
                return normalise_exception(err)
            error = Finalize.dependency_error_for_node(ref, pass_)
            if error is not None:
                return error
        for ref in refs:
            if pass_.futures.get(ref) is None:
                continue
            inner = Finalize._completion(pass_, ref)
            if inner is not None and inner.done() and not inner.cancelled():
                error = inner.exception()
                if error is not None:
                    if isinstance(error, ChildFailure):
                        return error.error
                    return normalise_exception(error)
        return None

    @staticmethod
    def finalize_pending(node, pass_, inner, group):
        pending = group.pending
        state = pending.state
        if state is None:
            if not (inner.done() and not inner.cancelled() and inner.exception() is None):
                return
            try:
                result = inner.result()
            except BaseException:
                return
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
        if inner.done():
            value = None
            exc = None
            if not inner.cancelled():
                try:
                    value = ChildResult.unwrap(inner.result())
                except BaseException as error:
                    exc = error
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
            returned = state.returned
            if isinstance(returned, RecursiveFuture):
                origin = returned.failure_origin
                if origin is not None:
                    cause = origin.error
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
                    inner = Finalize._completion(pass_, node)
                    if inner is not None and inner.done() and not inner.cancelled():
                        try:
                            value = ChildResult.unwrap(inner.result())
                        except BaseException as exc:
                            node._error = normalise_exception(exc)
                        else:
                            node.set_value(value, provisional=False)
                continue
            future = pass_.futures.get(node)
            if future is None:
                continue
            inner = Finalize._completion(pass_, node)
            if inner is None:
                continue
            group = pass_.groups.get(node)
            if group is not None and group.pending is not None:
                Finalize.finalize_pending(node, pass_, inner, group)
            if inner.done() and not inner.cancelled():
                if inner.exception() is not None:
                    exc = inner.exception()
                    if isinstance(exc, ChildFailure):
                        exc = exc.error
                    pass_.final_errors.setdefault(node, normalise_exception(exc))
                else:
                    try:
                        value = ChildResult.unwrap(inner.result())
                    except BaseException:
                        pass
                    else:
                        if node not in pass_.final_errors:
                            node.set_value(value, provisional=False)
            if node in pass_.final_errors:
                node._error = pass_.final_errors[node]
                if node._has_value:
                    node.clear_value()

        root = graph._root
        root_future = pass_.futures.get(root)
        result_value = None
        error = None
        if root_future is not None:
            inner = Finalize._completion(pass_, root)
            if inner is None:
                root.set_value(result_value, provisional=False)
            elif inner.cancelled():
                if not pass_.ctx.cancelled.is_set():
                    cause = Finalize.dependency_error_for_node(root, pass_)
                    if cause is None:
                        cause = Finalize.returned_dependency_error(root, pass_)
                    error = cause or concurrent.futures.CancelledError()
            elif inner.done():
                exc = inner.exception()
                if exc is not None:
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
                        result_value = ChildResult.unwrap(inner.result())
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
            inner = Finalize._completion(pass_, node) if future is not None else None
            if (
                inner is not None
                and inner.done()
                and not inner.cancelled()
                and inner.exception() is None
            ):
                continue
            if inner is not None and inner.cancelled():
                cause = Finalize.dependency_error_for_node(node, pass_)
                if cause is not None:
                    reason, err = "dependency failed", cause
                elif pass_.ctx.cancelled.is_set():
                    reason, err = "cancelled", None
                elif run_failed:
                    reason, err = "cancelled (run failed)", None
                else:
                    reason, err = "cancelled", None
            elif inner is not None and inner.done():
                exc = inner.exception()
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
            if future is not None:
                inner = Finalize._completion(pass_, node)
                if inner is not None and inner.done():
                    if inner.cancelled():
                        if not pass_.ctx.cancelled.is_set():
                            cause = Finalize.dependency_error_for_node(node, pass_)
                            if cause is not None:
                                out.add(tuple(node.path))
                        continue
                    if inner.exception() is not None:
                        out.add(tuple(node.path))
            if node in pass_.final_errors:
                out.add(tuple(node.path))
            if node in getattr(pass_, "dispatch_errors", {}):
                out.add(tuple(node.path))
        return tuple(sorted(out))
