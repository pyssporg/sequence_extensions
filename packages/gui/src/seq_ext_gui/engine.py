"""Plan and execute a flow module inside the worker process.

The only supported configuration artifact is the engine's ``flow-plan/4``
override-and-exploration document. This module imports engine and user flow code;
the web process talks to it only through :mod:`seq_ext_gui.worker`.
"""

from __future__ import annotations

import contextlib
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
    to_engine_plan,
)
from .schema import schema_marker, validate_plan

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
    request: WorkerRequest, *, required_error: str | None = None
) -> dict[str, Any] | None:
    """Deep-copy and validate one current override-and-exploration document."""
    if request.plan is None:
        if required_error is not None:
            raise EngineError(required_error)
        return None
    document = to_engine_plan(request.plan)
    marker = document.get("schema")
    if marker != schema_marker():
        raise EngineError(
            f"unsupported plan document schema {marker!r}; only {schema_marker()} is supported"
        )
    require_plan_document(document)
    validate_plan(document)
    return document


def _form_root_inputs(fn: Any, values: dict[str, Any] | None) -> dict[str, Any]:
    """Decode discovery-form values only for fresh construction without a plan."""
    signature = inspect.signature(fn.fn)
    types = {
        parameter.name: _annotation_name(parameter.annotation)
        for parameter in signature.parameters.values()
        if parameter.kind in {parameter.POSITIONAL_OR_KEYWORD, parameter.KEYWORD_ONLY}
    }
    return {
        name: decode_value(value, types.get(name, "")) for name, value in (values or {}).items()
    }


def plan(request: WorkerRequest) -> PlanResult:
    """Restore or freshly construct through one direct runner planning path."""
    started = time.monotonic()
    try:
        document = _gate_document(request)
        if document is not None and request.root_inputs is not None:
            raise EngineError("root_inputs are accepted only without a plan document")
        with _loaded_module(request) as (flow_file, module):
            available = sorted(find_nodes(module))
            selected = request.flow_name
            root_inputs = None
            if document is None:
                selected, fn = select_flow(module, selected)
                root_inputs = _form_root_inputs(fn, request.root_inputs)
            outcome = run_flow(
                module,
                flow_name=selected,
                document=document,
                root_inputs=root_inputs,
                cwd=flow_file.parent,
                plan_only=True,
                expand_auto=request.expand_auto,
            )
        validate_plan(outcome.plan)
        return PlanResult(
            ok=True,
            mode="plan",
            flow_name=outcome.flow_name,
            available_flows=available,
            plan=outcome.plan,
            plan_synchronized=request.expand_auto,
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
            run = getattr(exc, "run", None)
            projected = project_run(run) if run is not None else None
            run_result = (
                RunResult(**projected)
                if projected is not None
                else RunResult(status="error", error=str(exc), error_type=type(exc).__name__)
            )
            failed_plan = to_engine_plan(getattr(exc, "plan", None) or document)
            validate_plan(failed_plan)
            return _error_result(
                request,
                exc,
                started,
                "execute",
                plan=failed_plan,
                plan_synchronized=run is not None,
                run=run_result,
                flow_name=getattr(exc, "flow_name", None) or request.flow_name,
            )
        return ExecuteResult(
            ok=True,
            mode="execute",
            flow_name=outcome.flow_name,
            plan=outcome.plan,
            plan_synchronized=True,
            run=RunResult(**outcome.to_dict()["run"]),
            duration_ms=_elapsed_ms(started),
        )
    except Exception as exc:
        return _error_result(request, exc, started, "execute")


def resolve(request: WorkerRequest) -> ResolveResult:
    """Resolve a known occurrence or effective-auto exploration without a run log."""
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
            plan=inspection.plan,
            plan_synchronized=True,
            resolved=[ResolvedNode(**node) for node in inspection.nodes],
            duration_ms=_elapsed_ms(started),
        )
    except Exception as exc:
        return _error_result(request, exc, started, "resolve")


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
    if isinstance(value, bool | str):
        return value, None
    if isinstance(value, int):
        if abs(value) > 9007199254740991:
            return str(value), "unsafe integer"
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


def _error_result(
    request: WorkerRequest,
    exc: Exception,
    started: float,
    mode: str,
    *,
    plan: dict[str, Any] | None = None,
    plan_synchronized: bool = False,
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
        plan_synchronized=plan_synchronized,
        run=run,
        error=str(exc),
        error_type=type(exc).__name__,
        traceback=traceback.format_exc(),
        duration_ms=_elapsed_ms(started),
    )


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)
