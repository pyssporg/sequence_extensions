"""Plan and execute a flow module inside the worker process.

The only configuration artifact is the engine's ``flow-plan/3`` graph
document.  This module imports ``sequence_extensions`` and user flow code; the
web process talks to it through :mod:`seq_ext_gui.worker`.
"""

from __future__ import annotations

import contextlib
import copy
import inspect
import json
import math
import time
import traceback
from pathlib import Path
from typing import Any

from sequence_extensions.flow_runner import find_nodes
from sequence_extensions.flow_runner.headless import (
    load_flow_module,
    project_run,
    require_plan_document,
    resolve_flow,
    run_flow,
    select_flow,
)

from .contracts import (
    DiscoverResult,
    ExecuteResult,
    NodeCard,
    ParamSpec,
    PlanResult,
    ResolvedNode,
    ResolveResult,
    RunResult,
    WorkerRequest,
    WorkerResult,
    decode_value,
    encode_value,
    to_engine_plan,
)
from .schema import has_required_keys, schema_marker, validate_plan

_RESULT_TYPES: dict[str, type[WorkerResult]] = {
    "plan": PlanResult,
    "discover": DiscoverResult,
    "execute": ExecuteResult,
    "resolve": ResolveResult,
}


class EngineError(ValueError):
    """A handled config/flow error that becomes ``ok=false``."""

    def __init__(self, message: str, *, available_flows: list[str] | None = None) -> None:
        super().__init__(message)
        self.available_flows = list(available_flows or [])


def _flow_file(request: WorkerRequest) -> Path:
    return Path(request.flow_file).expanduser().resolve()


@contextlib.contextmanager
def _loaded_module(request: WorkerRequest):
    """Resolve the flow file and import it with its directory as cwd."""
    flow_file = _flow_file(request)
    with contextlib.chdir(flow_file.parent):
        yield flow_file, load_flow_module(flow_file)


def _gate_document(
    request: WorkerRequest,
    *,
    required_error: str | None = None,
    allow_partial_seed: bool = False,
) -> dict[str, Any] | None:
    """Deep-copy and validate the request plan; gate partial seeds separately."""
    if request.plan is None:
        if required_error is not None:
            raise EngineError(required_error)
        return None
    document = to_engine_plan(request.plan)
    require_plan_document(document)
    if allow_partial_seed and not has_required_keys(document):
        return document
    validate_plan(document)
    return document


def plan(request: WorkerRequest) -> PlanResult:
    """Compose the root and build its wire plan without executing child node bodies."""
    started = time.monotonic()
    try:
        seed_plan = _gate_document(request, allow_partial_seed=True)
        with _loaded_module(request) as (flow_file, module):
            selected, fn = select_flow(module, request.flow_name)
            available = sorted(find_nodes(module))
        root_kwargs = _root_parameters(fn, seed_plan)
        fresh = run_flow(
            module,
            flow_name=selected,
            root_inputs=root_kwargs,
            cwd=flow_file.parent,
            plan_only=True,
        ).plan
        document = fresh
        warnings: list[str] = []
        if seed_plan is not None:
            override, seed_warnings = _override_from_plan(seed_plan, fresh)
            warnings.extend(seed_warnings)
            if override:
                document = run_flow(
                    module,
                    flow_name=selected,
                    document=fresh,
                    overrides=[override],
                    cwd=flow_file.parent,
                    plan_only=True,
                ).plan
        validate_plan(document)
        wire_plan = _wire_plan(document)
        return PlanResult(
            ok=True,
            mode="plan",
            flow_name=selected,
            available_flows=available,
            plan=wire_plan,
            warnings=warnings,
            duration_ms=_elapsed_ms(started),
        )
    except Exception as exc:
        return _error_result(request, exc, started, "plan")


def discover(request: WorkerRequest) -> DiscoverResult:
    """List every ``@node`` in the flow module without running node bodies."""
    started = time.monotonic()
    try:
        with _loaded_module(request) as (_flow_file_path, module):
            cards = [_node_card(name, node) for name, node in find_nodes(module).items()]
        return DiscoverResult(
            ok=True,
            mode="discover",
            nodes=cards,
            duration_ms=_elapsed_ms(started),
        )
    except Exception as exc:
        return _error_result(request, exc, started, "discover")


def execute(request: WorkerRequest) -> ExecuteResult:
    """Run the request's plan document.  Flow failures are ``ok=false``."""
    started = time.monotonic()
    try:
        document = _gate_document(request, required_error="execute requires a plan")
        flow_file = _flow_file(request)
        try:
            outcome = run_flow(
                flow_file,
                flow_name=request.flow_name,
                document=document,
                log=request.log_dir,
                cwd=flow_file.parent,
            )
        except Exception as exc:
            wire_plan = _wire_plan(document)
            run = getattr(exc, "run", None)
            projected = project_run(run) if run is not None else None
            run_result = (
                RunResult(**projected)
                if projected is not None
                else RunResult(status="error", error=str(exc), error_type=type(exc).__name__)
            )
            return _error_result(
                request,
                exc,
                started,
                "execute",
                plan=wire_plan,
                run=run_result,
                flow_name=getattr(exc, "flow_name", None) or request.flow_name,
            )
        wire_plan = _wire_plan(document)
        return ExecuteResult(
            ok=True,
            mode="execute",
            flow_name=outcome.flow_name,
            plan=wire_plan,
            run=RunResult(**outcome.to_dict()["run"]),
            duration_ms=_elapsed_ms(started),
        )
    except Exception as exc:
        return _error_result(request, exc, started, "execute")


def resolve(request: WorkerRequest) -> ResolveResult:
    """Resolve a node occurrence or the auto_resolve frontier without a run log."""
    started = time.monotonic()
    try:
        document = _gate_document(request, required_error="resolve requires a plan")
        flow_file = _flow_file(request)
        target: dict[str, Any] | None = None
        if request.target is not None:
            target = request.target.model_dump(exclude_none=True)
        inspection = resolve_flow(
            flow_file,
            flow_name=request.flow_name,
            document=document,
            target=target,
            cwd=flow_file.parent,
        )
        return ResolveResult(
            ok=True,
            mode="resolve",
            flow_name=inspection.flow_name,
            plan=_wire_plan(inspection.plan),
            resolved=[ResolvedNode(**node) for node in inspection.nodes],
            duration_ms=_elapsed_ms(started),
        )
    except Exception as exc:
        return _error_result(request, exc, started, "resolve")


# ---------------------------------------------------------------- #
# Plan-document seeding
# ---------------------------------------------------------------- #
def _root_parameters(fn: Any, document: dict[str, Any] | None) -> dict[str, Any]:
    """Decode root parameters from the imported plan document into keyword arguments."""
    signature = inspect.signature(fn.fn)
    params = [
        parameter
        for parameter in signature.parameters.values()
        if parameter.kind in {parameter.POSITIONAL_OR_KEYWORD, parameter.KEYWORD_ONLY}
    ]
    types = {parameter.name: _annotation_name(parameter.annotation) for parameter in params}
    values: dict[str, Any] = {}
    unknown: list[str] = []
    for entry in (document or {}).get("parameters", ()):
        name = entry.get("name")
        if name not in types:
            if name is not None:
                unknown.append(name)
            continue
        value = entry.get("value")
        if value is not None:
            values[name] = decode_value(value, types[name])
    if unknown:
        listed = ", ".join(sorted(repr(name) for name in unknown))
        raise EngineError(f"unknown root parameter(s): {listed}")

    missing = [
        parameter.name
        for parameter in params
        if parameter.default is inspect.Parameter.empty and parameter.name not in values
    ]
    if missing:
        raise EngineError("missing required root parameter(s): " + ", ".join(missing))
    return values


def _override_from_plan(
    seed_plan: dict[str, Any], fresh: dict[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Re-apply node edits on top of the freshly planned document.

    Root parameters already reached the fresh construction through
    ``root_inputs``. Node edits target one occurrence by exact identity ``(name,
    path, instance)``. An imported-plan node without that identity (a legacy
    plan) or with an identity the fresh plan no longer contains is skipped with
    a warning; there is no name-wide fallback. Only values that differ from the
    fresh plan are emitted, so unchanged defaults are not pinned.
    """
    override: dict[str, Any] = {}
    warnings: list[str] = []

    fresh_by_identity = {
        (entry["name"], tuple(entry.get("path", ())), entry.get("instance", 1)): entry
        for entry in fresh.get("nodes", ())
    }

    node_overrides: list[dict[str, Any]] = []
    for entry in seed_plan.get("nodes", ()):
        name = entry.get("name")
        if name is None:
            continue
        if "path" not in entry or "instance" not in entry:
            warnings.append(
                f"node {name} has no identity in the imported plan; "
                "its edits were skipped; select and edit a current occurrence "
                "after automatic synchronization"
            )
            continue

        path = list(entry.get("path") or ())
        instance = entry["instance"]
        target = fresh_by_identity.get((name, tuple(path), instance))
        if target is None:
            warnings.append(
                f"node {name} #{instance} no longer exists in the re-planned flow; "
                "select and edit a current occurrence after automatic synchronization"
            )
            continue

        fresh_params = {param["name"]: param for param in target.get("params", ())}
        params = []
        for param in entry.get("params", ()):
            param_name = param.get("name")
            fresh_param = fresh_params.get(param_name)
            if fresh_param is None:
                warnings.append(
                    f"parameter {param_name} on node {name} #{instance} no longer "
                    "exists in the re-planned flow; skipped"
                )
                continue
            type_hint = fresh_param.get("type", "")
            seed_value = decode_value(param.get("value"), type_hint)
            fresh_value = decode_value(fresh_param.get("value"), type_hint)
            if seed_value == fresh_value:
                continue
            if fresh_param.get("read_only"):
                reason = fresh_param.get("reason") or "read-only"
                warnings.append(
                    f"parameter {param_name} on node {name} #{instance} is read-only "
                    f"({reason}); skipped"
                )
                continue
            params.append({"name": param_name, "value": seed_value})

        spec: dict[str, Any] = {"name": name, "path": path, "instance": instance}
        if params:
            spec["params"] = params

        policy = entry.get("policy")
        if isinstance(policy, dict):
            fresh_policy = target.get("policy") or {}
            changed_policy = {
                field: policy[field]
                for field in fresh_policy
                if field in policy and policy[field] != fresh_policy[field]
            }
            if changed_policy:
                spec["policy"] = changed_policy

        fresh_auto = bool(target.get("auto_resolve", False))
        seed_auto = bool(entry.get("auto_resolve", False))
        if seed_auto != fresh_auto:
            spec["auto_resolve"] = seed_auto

        if "params" in spec or "policy" in spec or "auto_resolve" in spec:
            node_overrides.append(spec)

    if node_overrides:
        override["nodes"] = node_overrides
    return override, warnings


def _node_card(name: str, node: Any) -> NodeCard:
    doc = (inspect.getdoc(node) or "").strip()
    lines = doc.splitlines()
    summary = lines[0] if lines else ""
    description = "\n".join(lines[1:]).strip()
    wrapped = getattr(node, "fn", node)
    return NodeCard(
        name=name,
        summary=summary,
        description=description,
        signature=_signature_preview(wrapped),
        params=_param_specs(wrapped),
    )


def _param_specs(fn: Any) -> list[ParamSpec]:
    """Describe the root parameters discovery exposes, by signature only."""
    signature = inspect.signature(fn)
    return [
        _param_spec(parameter)
        for parameter in signature.parameters.values()
        if parameter.kind in {parameter.POSITIONAL_OR_KEYWORD, parameter.KEYWORD_ONLY}
    ]


def _param_spec(parameter: inspect.Parameter) -> ParamSpec:
    default, note = _display_default(parameter.default)
    return ParamSpec(
        name=parameter.name,
        type=_annotation_name(parameter.annotation),
        required=parameter.default is inspect.Parameter.empty,
        default=default,
        default_note=note,
    )


def _display_default(value: Any) -> tuple[Any, str | None]:
    """Return a JSON-safe default and an optional note explaining a lossy one."""
    if value is inspect.Parameter.empty:
        return None, None
    if isinstance(value, Path):
        return str(value), None
    if isinstance(value, bool | int | str):
        return value, None
    if isinstance(value, float):
        if math.isfinite(value):
            return value, None
        return repr(value), "non-finite float"
    if isinstance(value, list | tuple | dict):
        try:
            return json.loads(json.dumps(value)), None
        except (TypeError, ValueError):
            return None, f"unsupported value type: {type(value).__name__}"
    return None, f"unsupported value type: {type(value).__name__}"


def _signature_preview(fn: Any) -> str:
    """Render ``inspect.signature`` using readable annotation names."""
    signature = inspect.signature(fn)
    parameters = list(signature.parameters.values())
    rendered: list[str] = []
    keyword_only_marker = False
    positional_only_marker = False

    for index, parameter in enumerate(parameters):
        if parameter.kind is inspect.Parameter.KEYWORD_ONLY and not keyword_only_marker:
            if not any(
                earlier.kind is inspect.Parameter.VAR_POSITIONAL for earlier in parameters[:index]
            ):
                rendered.append("*")
            keyword_only_marker = True

        prefix = ""
        if parameter.kind is inspect.Parameter.VAR_POSITIONAL:
            prefix = "*"
        elif parameter.kind is inspect.Parameter.VAR_KEYWORD:
            prefix = "**"
        text = prefix + parameter.name
        annotation = _annotation_name(parameter.annotation)
        if annotation:
            text += f": {annotation}"
        if parameter.default is not inspect.Parameter.empty:
            text += f" = {parameter.default!r}"
        rendered.append(text)

        if (
            parameter.kind is inspect.Parameter.POSITIONAL_ONLY
            and not positional_only_marker
            and (
                index + 1 == len(parameters)
                or parameters[index + 1].kind is not inspect.Parameter.POSITIONAL_ONLY
            )
        ):
            rendered.append("/")
            positional_only_marker = True

    preview = f"({', '.join(rendered)})"
    returns = _annotation_name(signature.return_annotation)
    return f"{preview} -> {returns}" if returns else preview


def _annotation_name(annotation: Any) -> str:
    if annotation is inspect.Parameter.empty:
        return ""
    if isinstance(annotation, str):
        return annotation
    return getattr(annotation, "__name__", str(annotation))


# ---------------------------------------------------------------- #
# Wire plan encoding
# ---------------------------------------------------------------- #
def _wire_plan(document: dict[str, Any]) -> dict[str, Any]:
    """Encode the engine document for the wire; engine fields stay intact."""
    wire = copy.deepcopy(document)
    wire["schema"] = document.get("schema", schema_marker())
    wire["parameters"] = [_wire_param(raw) for raw in document.get("parameters", ())]
    wire["nodes"] = [
        {
            **node,
            "path": list(node.get("path", ())),
            "params": [_wire_param(raw) for raw in node.get("params", ())],
        }
        for node in document.get("nodes", ())
    ]
    wire["edges"] = [dict(edge) for edge in document.get("edges", ())]
    return wire


def _wire_param(raw: dict[str, Any]) -> dict[str, Any]:
    param = dict(raw)
    if "value" in param:
        param["value"] = encode_value(param["value"])
    if "default" in param:
        param["default"] = encode_value(param["default"])
    return param


def _error_result(
    request: WorkerRequest,
    exc: Exception,
    started: float,
    mode: str,
    *,
    plan: dict[str, Any] | None = None,
    run: RunResult | None = None,
    flow_name: str | None = None,
) -> WorkerResult:
    result_type = _RESULT_TYPES.get(mode, WorkerResult)
    return result_type(
        ok=False,
        mode=mode,
        flow_name=flow_name or getattr(exc, "flow_name", None) or request.flow_name,
        available_flows=list(getattr(exc, "available_flows", [])),
        plan=plan,
        run=run,
        error=str(exc),
        error_type=type(exc).__name__,
        traceback=traceback.format_exc(),
        duration_ms=_elapsed_ms(started),
    )


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)
