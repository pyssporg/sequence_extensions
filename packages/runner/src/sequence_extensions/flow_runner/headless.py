"""Headless run API: load a module, select a flow, gate the plan, run it.

One public unit that loads a module, selects a flow, gates the plan, and runs
it, returning a :class:`HeadlessRun`.  The CLI (:mod:`flow_runner`) is a thin
adapter over :func:`run_flow`; it re-derives no module loading, flow selection,
plan-schema gate, or run projection.

The engine's ``flow-plan/3`` graph document remains the only wire contract:
``run_flow`` creates the root with :class:`~sequence_extensions.flow.FlowExecutor`'s
``lazy_root``, builds the graph with ``construct`` and ``export_plan``, applies
overrides with ``override``, or accepts a supplied document through
``lazy_root(..., plan=...)`` and ``construct(..., plan=...)``, and then runs it
with ``run``.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib
import importlib.util
import inspect
import math
import os
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from sequence_extensions.flow import FlowExecutor

from ._internal.discovery import Discovery

__all__ = [
    "HeadlessInspection",
    "HeadlessRun",
    "json_safe",
    "load_flow_module",
    "project_run",
    "require_plan_document",
    "resolve_flow",
    "run_flow",
    "select_flow",
]

#: The document schema marker this runner accepts.
SCHEMA_MARKER = "flow-plan/3"

OVERRIDE_KEYS = frozenset({"parameters", "nodes"})
NODE_OVERRIDE_KEYS = frozenset({"name", "path", "instance", "params", "policy", "auto_resolve"})
TARGET_KEYS = frozenset({"name", "path", "instance"})


def json_safe(value: Any, seen=None) -> Any:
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
        if seen is None:
            seen = set()
        marker = id(value)
        if marker in seen:
            return {"type": type(value).__name__, "cycle": True}
        seen.add(marker)
        try:
            if isinstance(value, (list, tuple)):
                return [json_safe(item, seen) for item in value]
            if isinstance(value, (set, frozenset)):
                items = [json_safe(item, seen) for item in value]
                return sorted(items, key=lambda item: (type(item).__name__, str(item)))
            return {str(key): json_safe(item, seen) for key, item in value.items()}
        finally:
            seen.discard(marker)
    return str(value)


def project_run(run) -> dict | None:
    """Project a run account to plain JSON-safe data, or ``None``."""
    if run is None:
        return None
    error = run.error
    return {
        "status": run.status,
        "result": json_safe(run.result),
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
            "run": project_run(self.run),
        }

    @staticmethod
    def _json_safe(value: Any, seen=None) -> Any:
        return json_safe(value, seen)

    @staticmethod
    def _run_projection(run) -> dict | None:
        return project_run(run)


@dataclass(frozen=True)
class HeadlessInspection:
    """One resolved graph's expansion: flow name, plan, and node snapshots."""

    flow_name: str
    plan: dict
    nodes: list[dict]

    def to_dict(self) -> dict:
        """Plain-data projection: ``{"flow_name", "plan", "nodes"}``."""
        return {
            "flow_name": self.flow_name,
            "plan": self.plan,
            "nodes": self.nodes,
        }


class ModuleLoader:
    """Namespace for importing a flow module from a name, file, or directory."""

    @staticmethod
    def load_flow_module(source: str | Path) -> ModuleType:
        """Import a flow module from a dotted name, a ``.py`` file, or a directory.

        A dotted name is imported normally.  A ``.py`` file is loaded by path under
        a synthetic module name derived from its resolved path.  A directory is
        imported as a package with its parent on ``sys.path``.

        Raises ``ValueError`` for a non-``.py`` file, ``FileNotFoundError`` for a
        missing path, and ``ImportError`` when the import itself fails.
        """
        if isinstance(source, Path) or ModuleLoader.looks_like_path(str(source)):
            return ModuleLoader.load_path(source)

        try:
            return importlib.import_module(str(source))
        except Exception as exc:
            raise ImportError(f"cannot import module {str(source)!r}: {exc}") from None

    @staticmethod
    def looks_like_path(text: str) -> bool:
        """A string is a path when it exists, ends in ``.py``, or has a separator."""
        return text.endswith(".py") or os.sep in text or "/" in text or Path(text).exists()

    @staticmethod
    def load_path(source: str | Path) -> ModuleType:
        path = Path(source).expanduser().resolve()
        label = str(source)
        if not path.exists():
            raise FileNotFoundError(
                f"cannot import module {label!r}: flow module not found: {path}"
            )
        if path.is_dir():
            return ModuleLoader.import_directory(path, label)
        if path.suffix != ".py":
            raise ValueError(
                f"cannot import module {label!r}: flow file must be a .py file: {path}"
            )
        return ModuleLoader.import_file(path, label)

    @staticmethod
    def import_directory(path: Path, label: str) -> ModuleType:
        parent = str(path.parent)
        if parent not in sys.path:
            sys.path.insert(0, parent)
        importlib.invalidate_caches()
        try:
            return importlib.import_module(path.name)
        except Exception as exc:
            raise ImportError(f"cannot import module {label!r}: {exc}") from None

    @staticmethod
    def import_file(path: Path, label: str) -> ModuleType:
        parent = str(path.parent)
        if parent not in sys.path:
            sys.path.insert(0, parent)
        importlib.invalidate_caches()

        # A stable synthetic name derived from the resolved path; registered before
        # exec so dataclasses and pickle can find the module by name.
        name = "_flow_runner_" + hashlib.sha256(str(path).encode()).hexdigest()[:12]
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError(
                f"cannot import module {label!r}: cannot load Python module from {path}"
            )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            sys.modules.pop(name, None)
            raise ImportError(f"cannot import module {label!r}: {exc}") from None
        return module


class FlowSelection:
    """Namespace for selecting the root flow from a loaded module."""

    @staticmethod
    def select_flow(module: ModuleType, flow_name: str | None = None) -> tuple[str, Any]:
        """Return the root node to run: the only one, or the exact ``flow_name``.

        Raises ``ValueError`` when no flow name is given and the module does not
        define exactly one node, or when ``flow_name`` does not match a node.
        """
        nodes = Discovery.find_nodes(module)
        available = sorted(nodes)

        if flow_name is None:
            if len(nodes) != 1:
                raise FlowSelection.selection_error(
                    f"no flow selected; {len(available)} available: "
                    f"{FlowSelection.format_names(available)}",
                    available,
                )
            selected_name, fn = next(iter(nodes.items()))
            return selected_name, fn

        fn = nodes.get(flow_name)
        if fn is None:
            module_name = getattr(module, "__name__", module)
            raise FlowSelection.selection_error(
                f"no flow {flow_name!r} in module {module_name!r}; "
                f"available: {FlowSelection.format_names(available)}",
                available,
            )
        return flow_name, fn

    @staticmethod
    def format_names(available: list[str]) -> str:
        return ", ".join(available) if available else "none"

    @staticmethod
    def selection_error(message: str, available: list[str]) -> ValueError:
        error = ValueError(message)
        error.available_flows = list(available)
        return error


class PlanRunner:
    """Namespace for gating, planning, overriding, and running a selected flow."""

    @staticmethod
    def load_selected(source, flow_name):
        """Load ``source`` when needed and select the requested flow."""
        module = source if isinstance(source, ModuleType) else load_flow_module(source)
        return FlowSelection.select_flow(module, flow_name)

    @staticmethod
    @contextlib.contextmanager
    def flow_error_context(flow_name: str):
        """Tag exceptions with the selected flow name when none is set."""
        try:
            yield
        except Exception as exc:
            if getattr(exc, "flow_name", None) is None:
                exc.flow_name = flow_name
            raise

    @staticmethod
    def gate_document(document):
        """Return ``document`` unchanged when valid, or ``None``."""
        if document is None:
            return None
        return PlanRunner.require_plan_document(document)

    @staticmethod
    def build_graph(flow: FlowExecutor, node, *, document, root_inputs):
        """Construct the graph from a gated plan document or root inputs."""
        if document is not None:
            return PlanRunner.construct_from_document(flow, node, document)
        return PlanRunner.construct_from_root_inputs(flow, node, dict(root_inputs or {}))

    @staticmethod
    def construct_from_document(flow: FlowExecutor, node, document):
        """Build the graph from the selected node and a plan document."""
        handle = flow.lazy_root(node, plan=document)
        return flow.construct(handle, plan=document, expand=True)

    @staticmethod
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
        with PlanRunner.chdir(cwd):
            selected, node = PlanRunner.load_selected(source, flow_name)
            with PlanRunner.flow_error_context(selected):
                executor_kwargs = dict(executor_options or {})
                if log is not None:
                    executor_kwargs["log"] = log
                with FlowExecutor(**executor_kwargs) as flow:
                    document = PlanRunner.gate_document(document)
                    graph = PlanRunner.build_graph(
                        flow, node, document=document, root_inputs=root_inputs
                    )
                    graph = PlanRunner.override_graph(flow, graph, node, overrides)
                    document = flow.export_plan(graph, values=True)
                    if plan_only:
                        return HeadlessRun(flow_name=selected, plan=document, run=None)
                    run = flow.run(graph)
            return HeadlessRun(flow_name=selected, plan=document, run=run)

    @staticmethod
    def resolve_flow(
        source: ModuleType | str | Path,
        *,
        flow_name: str | None = None,
        document: dict | None = None,
        root_inputs: Mapping[str, Any] | None = None,
        overrides: Iterable[dict] = (),
        target: Mapping[str, Any] | None = None,
        cwd: str | Path | None = None,
        executor_options: Mapping[str, Any] | None = None,
    ) -> HeadlessInspection:
        """Expand a chosen node occurrence or the auto_resolve frontier.

        Resolving runs only the needed nodes and writes no run log; the result
        carries the expanded plan and provisional snapshots of its nodes.
        """
        overrides = list(overrides)
        with PlanRunner.chdir(cwd):
            selected, node = PlanRunner.load_selected(source, flow_name)
            with PlanRunner.flow_error_context(selected):
                target_spec = PlanRunner.parse_target(target)
                executor_kwargs = dict(executor_options or {})
                executor_kwargs.setdefault("log", None)
                with FlowExecutor(**executor_kwargs) as flow:
                    document = PlanRunner.gate_document(document)
                    graph = PlanRunner.build_graph(
                        flow, node, document=document, root_inputs=root_inputs
                    )
                    if target_spec is not None:
                        PlanRunner.locate_target(flow, graph, document, target)
                    graph = PlanRunner.override_graph(flow, graph, node, overrides)
                    if target_spec is None:
                        snapshot = flow.resolve(graph)
                    else:
                        target_node = PlanRunner.locate_target(
                            flow, graph, document, target
                        )
                        snapshot = flow.resolve(graph, target_node)
                    plan = flow.export_plan(graph, values=True)
                    snapshots = []
                    for entry in plan["nodes"]:
                        found = graph.find(
                            entry["name"], path=entry["path"], instance=entry["instance"]
                        )
                        provisional = found in snapshot
                        snapshots.append(
                            {
                                "name": found.name,
                                "path": list(found.path),
                                "instance": found.instance,
                                "provisional": provisional,
                                "value": (
                                    json_safe(snapshot[found]) if provisional else None
                                ),
                            }
                        )
                    inspection = HeadlessInspection(
                        flow_name=selected, plan=plan, nodes=snapshots
                    )
                return inspection

    @staticmethod
    def parse_identity(spec: Mapping[str, Any], *, label: str, allowed_keys=None):
        """Validate one node identity; return ``(name, path_or_none, instance_or_none)``."""
        if not isinstance(spec, Mapping):
            raise ValueError(f"{label} must be a mapping, got {spec!r}")
        if allowed_keys is not None:
            unknown = set(spec) - set(allowed_keys)
            if unknown:
                raise ValueError(f"unknown {label} key(s) {sorted(unknown)}")
        name = spec.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"{label} needs a node name")
        has_path = "path" in spec
        has_instance = "instance" in spec
        if has_path != has_instance:
            raise ValueError(
                f"{label} {name!r} must provide both 'path' and 'instance' or neither"
            )
        if not has_path:
            return name, None, None
        path = spec["path"]
        if not isinstance(path, (list, tuple)) or not all(isinstance(part, str) for part in path):
            raise ValueError(f"{label} {name!r} path must be a list of strings")
        instance = spec["instance"]
        if isinstance(instance, bool) or not isinstance(instance, int) or instance < 1:
            raise ValueError(f"{label} {name!r} instance must be a positive integer")
        return name, list(path), instance

    @staticmethod
    def parse_target(target: Mapping[str, Any] | None):
        """Validate a resolve target mapping; return ``(name, path, instance)``."""
        if target is None:
            return None
        return PlanRunner.parse_identity(target, label="target", allowed_keys=TARGET_KEYS)

    @staticmethod
    def locate_target(flow: FlowExecutor, graph, document, target):
        """Find the target, reconstructing ancestors from the plan when needed."""
        if isinstance(target, Mapping):
            name, path, instance = PlanRunner.parse_identity(
                target, label="target", allowed_keys=TARGET_KEYS
            )
        else:
            name, path, instance = target
        if path is None:
            return graph.find(name)
        try:
            return graph.find(name, path=path, instance=instance)
        except ValueError:
            if document is None:
                raise
        target_path = tuple(path)
        entries = []
        for entry in document.get("nodes", ()):
            entry_path = entry.get("path")
            if not isinstance(entry_path, list):
                continue
            entry_path_tuple = tuple(entry_path)
            if (
                len(entry_path_tuple) < len(target_path)
                and target_path[: len(entry_path_tuple)] == entry_path_tuple
            ):
                entries.append((entry_path_tuple, entry))
        entries.sort(key=lambda item: len(item[0]))
        seen = set()
        for _entry_path, entry in entries:
            key = (
                entry.get("name"),
                tuple(entry.get("path", ())),
                entry.get("instance"),
            )
            if key in seen:
                continue
            seen.add(key)
            try:
                ancestor = graph.find(
                    entry["name"], path=entry["path"], instance=entry["instance"]
                )
            except ValueError:
                continue
            flow.resolve(graph, ancestor)
            try:
                return graph.find(name, path=path, instance=instance)
            except ValueError:
                continue
        return graph.find(name, path=path, instance=instance)

    @staticmethod
    def require_plan_document(document: Any) -> dict:
        """Return ``document`` unchanged when it carries the ``flow-plan/3`` marker."""
        schema = document.get("schema") if isinstance(document, dict) else None
        if schema != SCHEMA_MARKER:
            raise ValueError(f"expected schema {SCHEMA_MARKER!r}, got {schema!r}")
        return document

    @staticmethod
    def construct_from_root_inputs(flow: FlowExecutor, node, root_inputs: dict):
        """Construct the graph from root inputs, respecting the reserved ``plan`` name."""
        if "plan" in root_inputs:
            document = PlanRunner.root_inputs_document(node, root_inputs)
            return PlanRunner.construct_from_document(flow, node, document)
        handle = flow.lazy_root(node, **root_inputs)
        return flow.construct(handle, expand=True)

    @staticmethod
    def root_inputs_document(node, root_inputs: dict) -> dict:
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

    @staticmethod
    def override_graph(flow: FlowExecutor, graph, node, overrides: Iterable[dict]):
        root_params: dict[str, Any] = {}
        node_overrides: list[dict] = []
        for override in overrides:
            if not isinstance(override, Mapping):
                raise ValueError(f"override must be a mapping, got {override!r}")
            unknown = set(override) - OVERRIDE_KEYS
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
            graph = PlanRunner.construct_from_document(flow, node, document)

        for entry in node_overrides:
            name, path, instance = PlanRunner.parse_identity(
                entry, label="node override", allowed_keys=NODE_OVERRIDE_KEYS
            )
            if path is not None:
                target = graph.find(name, path=path, instance=instance)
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
                auto_resolve=entry["auto_resolve"] if "auto_resolve" in entry else None,
            )
        return graph

    @staticmethod
    @contextlib.contextmanager
    def chdir(cwd: str | Path | None):
        if cwd is None:
            yield
            return
        previous = Path.cwd()
        os.chdir(cwd)
        try:
            yield
        finally:
            os.chdir(previous)


# Public module attributes stay aliases to the owning static methods.
load_flow_module = ModuleLoader.load_flow_module
select_flow = FlowSelection.select_flow
require_plan_document = PlanRunner.require_plan_document
resolve_flow = PlanRunner.resolve_flow
run_flow = PlanRunner.run_flow
root_inputs_document = PlanRunner.root_inputs_document
