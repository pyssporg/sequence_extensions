"""Headless run API: load a module, select a flow, gate the plan, run it.

One public unit that loads a module, selects a flow, gates the plan, and runs
it, returning a :class:`HeadlessRun`.  The CLI (:mod:`flow_runner`) is a thin
adapter over :func:`run_flow`; it re-derives no module loading, flow selection,
plan-schema gate, or run projection.

The engine's ``flow-plan/3`` graph document remains the only wire contract:
``run_flow`` builds one with :class:`~sequence_extensions.flow.FlowExecutor`'s
``construct`` and ``export_plan``, applies overrides with ``override``, or accepts
a supplied document through ``construct(..., plan=...)``, and then runs it
with ``run``.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib
import importlib.util
import math
import os
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from sequence_extensions.flow import FlowExecutor

from ._discovery import find_nodes

__all__ = [
    "HeadlessRun",
    "load_flow_module",
    "require_plan_document",
    "run_flow",
    "select_flow",
]

#: The document schema marker this runner accepts.
SCHEMA_MARKER = "flow-plan/3"

_OVERRIDE_KEYS = frozenset({"parameters", "nodes"})
_NODE_OVERRIDE_KEYS = frozenset({"name", "path", "instance", "params", "policy"})


@dataclass(frozen=True)
class HeadlessRun:
    """One headless unit's outcome: the selected flow, its plan, its run.

    ``run`` is ``None`` when the caller asked for the plan only.  ``to_dict``
    is the serializable projection both frontends can hand to their own wire
    formats.
    """

    flow_name: str
    plan: dict
    run: Any

    def to_dict(self) -> dict:
        """Plain-data projection: ``{"flow_name", "plan", "run"}``."""
        return {
            "flow_name": self.flow_name,
            "plan": self.plan,
            "run": _run_projection(self.run),
        }


# ---------------------------------------------------------------- #
# Module loading
# ---------------------------------------------------------------- #
def load_flow_module(source: str | Path) -> ModuleType:
    """Import a flow module from a dotted name, a ``.py`` file, or a directory.

    A dotted name is imported normally.  A ``.py`` file is loaded by path under
    a synthetic module name derived from its resolved path.  A directory is
    imported as a package with its parent on ``sys.path``.

    Raises ``ValueError`` for a non-``.py`` file, ``FileNotFoundError`` for a
    missing path, and ``ImportError`` when the import itself fails.
    """
    if isinstance(source, Path) or _looks_like_path(str(source)):
        return _load_path(source)

    try:
        return importlib.import_module(str(source))
    except Exception as exc:
        raise ImportError(f"cannot import module {str(source)!r}: {exc}") from None


def _looks_like_path(text: str) -> bool:
    """A string is a path when it exists, ends in ``.py``, or has a separator."""
    return text.endswith(".py") or os.sep in text or "/" in text or Path(text).exists()


def _load_path(source: str | Path) -> ModuleType:
    path = Path(source).expanduser().resolve()
    label = str(source)
    if not path.exists():
        raise FileNotFoundError(f"cannot import module {label!r}: flow module not found: {path}")
    if path.is_dir():
        return _import_directory(path, label)
    if path.suffix != ".py":
        raise ValueError(f"cannot import module {label!r}: flow file must be a .py file: {path}")
    return _import_file(path, label)


def _import_directory(path: Path, label: str) -> ModuleType:
    parent = str(path.parent)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    importlib.invalidate_caches()
    try:
        return importlib.import_module(path.name)
    except Exception as exc:
        raise ImportError(f"cannot import module {label!r}: {exc}") from None


def _import_file(path: Path, label: str) -> ModuleType:
    parent = str(path.parent)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    importlib.invalidate_caches()

    # A stable synthetic name derived from the resolved path; registered before
    # exec so dataclasses and pickle can find the module by name.
    name = "_flow_runner_" + hashlib.sha256(str(path).encode()).hexdigest()[:12]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot import module {label!r}: cannot load Python module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        sys.modules.pop(name, None)
        raise ImportError(f"cannot import module {label!r}: {exc}") from None
    return module


# ---------------------------------------------------------------- #
# Selection and the schema gate
# ---------------------------------------------------------------- #
def select_flow(module: ModuleType, flow_name: str | None = None) -> tuple[str, Any]:
    """Return the root node to run: the only one, or the exact ``flow_name``.

    Raises ``ValueError`` when no flow name is given and the module does not
    define exactly one node, or when ``flow_name`` does not match a node.
    """
    nodes = find_nodes(module)
    available = sorted(nodes)

    if flow_name is None:
        if len(nodes) != 1:
            raise _selection_error(
                f"no flow selected; {len(available)} available: {_format_names(available)}",
                available,
            )
        selected_name, fn = next(iter(nodes.items()))
        return selected_name, fn

    fn = nodes.get(flow_name)
    if fn is None:
        module_name = getattr(module, "__name__", module)
        raise _selection_error(
            f"no flow {flow_name!r} in module {module_name!r}; "
            f"available: {_format_names(available)}",
            available,
        )
    return flow_name, fn


def require_plan_document(document: Any) -> dict:
    """Return ``document`` unchanged when it carries the ``flow-plan/3`` marker."""
    schema = document.get("schema") if isinstance(document, dict) else None
    if schema != SCHEMA_MARKER:
        raise ValueError(f"expected schema {SCHEMA_MARKER!r}, got {schema!r}")
    return document


# ---------------------------------------------------------------- #
# The run unit
# ---------------------------------------------------------------- #
def run_flow(
    source: ModuleType | str | Path,
    *,
    flow_name: str | None = None,
    document: dict | None = None,
    root_inputs: Mapping[str, Any] | None = None,
    overrides: Iterable[dict] = (),
    log: str | Path | None = None,
    cwd: str | Path | None = None,
    plan_only: bool = False,
    executor_options: Mapping[str, Any] | None = None,
) -> HeadlessRun:
    """Load, select, gate, plan/override, and (unless ``plan_only``) execute.

    ``source`` may be an already-loaded module, which is then not re-imported;
    callers that must inspect the signature before planning pass the module
    they already loaded.  ``cwd`` is process-global: it is entered around load,
    plan, and execute and the previous directory is restored even when an
    exception escapes.

    ``executor_options`` are :class:`FlowExecutor` keywords (``max_workers``,
    ``process_workers``, ``summary``, ``fixed_clock``, ``name``); ``log`` sets
    the run-log directory when given, and a plan document never carries them.
    """
    with _chdir(cwd):
        module = source if isinstance(source, ModuleType) else load_flow_module(source)
        selected, node = select_flow(module, flow_name)
        try:
            executor_kwargs = dict(executor_options or {})
            if log is not None:
                executor_kwargs["log"] = log
            with FlowExecutor(**executor_kwargs) as flow:
                if document is not None:
                    document = require_plan_document(document)
                    graph = flow.construct(node, plan=document)
                else:
                    graph = _construct_from_root_inputs(flow, node, dict(root_inputs or {}))
                graph = _override_graph(flow, graph, node, overrides)
                document = flow.export_plan(graph, values=True)
                if plan_only:
                    return HeadlessRun(flow_name=selected, plan=document, run=None)
                run = flow.run(graph)
        except Exception as exc:
            if getattr(exc, "flow_name", None) is None:
                exc.flow_name = selected
            raise
        return HeadlessRun(flow_name=selected, plan=document, run=run)


def _construct_from_root_inputs(flow: FlowExecutor, node, root_inputs: dict):
    """Construct the graph from root inputs, respecting the reserved ``plan`` name."""
    if "plan" not in root_inputs:
        return flow.construct(node, **root_inputs)
    return flow.construct(node, plan=_root_inputs_document(node, root_inputs))


def _root_inputs_document(node, root_inputs: dict) -> dict:
    import inspect

    fn = getattr(node, "fn", node)
    signature = inspect.signature(fn)
    known = {
        name
        for name, parameter in signature.parameters.items()
        if parameter.kind not in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD)
    }
    unknown = sorted(set(root_inputs) - known)
    if unknown and not any(
        parameter.kind is parameter.VAR_KEYWORD for parameter in signature.parameters.values()
    ):
        raise ValueError(f"unknown root input(s) {unknown}")
    parameters = []
    for name, parameter in signature.parameters.items():
        if parameter.kind in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD):
            continue
        annotation = parameter.annotation
        if annotation is inspect.Parameter.empty:
            type_name = ""
        elif isinstance(annotation, str):
            type_name = annotation
        else:
            type_name = getattr(annotation, "__name__", str(annotation))
        has_default = parameter.default is not inspect.Parameter.empty
        entry = {
            "name": name,
            "type": type_name,
            "required": not has_default,
            "default": None if not has_default else parameter.default,
        }
        if name in root_inputs:
            entry["value"] = root_inputs[name]
        parameters.append(entry)
    for name in sorted(set(root_inputs) - known):
        parameters.append(
            {
                "name": name,
                "type": "",
                "required": False,
                "default": None,
                "value": root_inputs[name],
            }
        )
    return {"schema": SCHEMA_MARKER, "parameters": parameters, "nodes": [], "edges": []}


def _override_graph(flow: FlowExecutor, graph, node, overrides: Iterable[dict]):
    root_params: dict[str, Any] = {}
    node_overrides: list[dict] = []
    for override in overrides:
        if not isinstance(override, Mapping):
            raise ValueError(f"override must be a mapping, got {override!r}")
        unknown = set(override) - _OVERRIDE_KEYS
        if unknown:
            raise ValueError(
                f"unsupported override key(s) {sorted(unknown)} for {SCHEMA_MARKER}; "
                "executor settings belong to FlowExecutor"
            )
        for entry in override.get("parameters", ()):
            if not isinstance(entry, Mapping) or "name" not in entry or "value" not in entry:
                raise ValueError("root parameter override needs name and value")
            root_params[entry["name"]] = entry["value"]
        for entry in override.get("nodes", ()):
            node_overrides.append(entry)

    if root_params:
        flow.override(graph, None, params=root_params)
        document = flow.export_plan(graph, values=True)
        graph = flow.construct(node, plan=document)

    for entry in node_overrides:
        if not isinstance(entry, Mapping):
            raise ValueError(f"node override must be a mapping, got {entry!r}")
        unknown = set(entry) - _NODE_OVERRIDE_KEYS
        if unknown:
            raise ValueError(f"unknown node override key(s) {sorted(unknown)}")
        name = entry.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("node override needs a node name")
        has_path = "path" in entry
        has_instance = "instance" in entry
        if has_path != has_instance:
            raise ValueError(
                f"node override for {name!r} must provide both 'path' and 'instance' or neither"
            )
        if has_path:
            target = graph.find(name, path=entry["path"], instance=entry["instance"])
        else:
            target = graph.find(name)
        params = {}
        for spec in entry.get("params", ()):
            if not isinstance(spec, Mapping) or "name" not in spec or "value" not in spec:
                raise ValueError("node parameter override needs name and value")
            params[spec["name"]] = spec["value"]
        policy = entry.get("policy")
        if policy is not None and not isinstance(policy, Mapping):
            raise ValueError(f"policy override for node {name!r} must be a mapping")
        flow.override(
            graph,
            target,
            params=params or None,
            policy=None if policy is None else dict(policy),
        )
    return graph


# ---------------------------------------------------------------- #
# Helpers
# ---------------------------------------------------------------- #
@contextlib.contextmanager
def _chdir(cwd: str | Path | None):
    if cwd is None:
        yield
        return
    previous = Path.cwd()
    os.chdir(cwd)
    try:
        yield
    finally:
        os.chdir(previous)


def _format_names(available: list[str]) -> str:
    return ", ".join(available) if available else "none"


def _selection_error(message: str, available: list[str]) -> ValueError:
    error = ValueError(message)
    error.available_flows = list(available)
    return error


def _json_safe(value: Any, _seen=None) -> Any:
    """Deterministic JSON-safe projection of a run result."""
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return {"float": "nan"}
        if math.isinf(value):
            return {"float": "inf" if value > 0 else "-inf"}
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode("utf-8", "replace")
    if isinstance(value, (list, tuple, dict, set, frozenset)):
        if _seen is None:
            _seen = set()
        marker = id(value)
        if marker in _seen:
            return {"type": type(value).__name__, "cycle": True}
        _seen.add(marker)
        try:
            if isinstance(value, (list, tuple)):
                return [_json_safe(item, _seen) for item in value]
            if isinstance(value, (set, frozenset)):
                items = [_json_safe(item, _seen) for item in value]
                return sorted(items, key=lambda item: (type(item).__name__, str(item)))
            return {str(key): _json_safe(item, _seen) for key, item in value.items()}
        finally:
            _seen.discard(marker)
    return str(value)


def _run_projection(run) -> dict | None:
    if run is None:
        return None
    error = run.error
    return {
        "status": run.status,
        "result": _json_safe(run.result),
        "run_id": run.run_id,
        "node": run.node,
        "duration_ms": run.duration_ms,
        "attempt": run.attempt,
        "started": run.started,
        "ended": run.ended,
        "log": str(run.log) if run.log is not None else None,
        "error": str(error) if error is not None else None,
        "failed_nodes": [list(path) for path in run.failed_nodes],
    }
