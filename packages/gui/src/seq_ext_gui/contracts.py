"""Wire models shared by the HTTP API and the worker subprocess.

Everything that crosses a process boundary is defined here exactly once. The
configuration artifact is the engine's current ``flow-plan/4``
override-and-exploration document. Documents cross as lossless plain
dictionaries; the engine's published schema defines their shape.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def to_engine_plan(plan_dict: dict[str, Any]) -> dict[str, Any]:
    """Return a deep copy of *plan_dict*."""
    return copy.deepcopy(plan_dict)


class ParamSpec(BaseModel):
    """One root parameter of a ``@node`` as discovery reports it."""

    name: str
    type: str = ""
    required: bool = False
    default: Any = None
    default_note: str | None = None


class JobRequest(BaseModel):
    flow_file: str
    flow_name: str | None = None
    plan: dict[str, Any] | None = None
    root_inputs: dict[str, Any] | None = None
    expand_auto: bool = True

    model_config = ConfigDict(extra="forbid")


class ResolveTarget(BaseModel):
    name: str
    path: list[str] | None = None
    instance: int | None = Field(default=None, ge=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("name")
    @classmethod
    def _non_empty_name(cls, value: str) -> str:
        if not value:
            raise ValueError("target needs a node name")
        return value

    @field_validator("instance", mode="before")
    @classmethod
    def _reject_bool_instance(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("instance must be a positive integer")
        return value

    @model_validator(mode="after")
    def _pair_path_and_instance(self) -> ResolveTarget:
        if (self.path is None) != (self.instance is None):
            raise ValueError("target must provide both 'path' and 'instance' or neither")
        return self


class ResolveRequest(JobRequest):
    target: ResolveTarget | None = None


class WorkerRequest(ResolveRequest):
    mode: Literal["plan", "execute", "discover", "resolve"]
    log_dir: str | None = None


class RunResult(BaseModel):
    status: str
    result: Any = None
    run_id: str = ""
    node: str = ""
    duration_ms: int = 0
    attempt: int = 1
    started: str = ""
    ended: str = ""
    log: str | None = None
    error: str | None = None
    error_type: str | None = None
    failed_nodes: list[list[str]] = Field(default_factory=list)


class NodeCard(BaseModel):
    """One ``@node`` as the discovery view reports it."""

    name: str
    summary: str = ""
    description: str = ""
    signature: str = ""
    params: list[ParamSpec] = Field(default_factory=list)


class ResolvedNode(BaseModel):
    name: str
    path: list[str] = Field(default_factory=list)
    instance: int = 1
    provisional: bool = False
    value: Any = None


class WorkerResult(BaseModel):
    ok: bool
    mode: str = "plan"
    flow_name: str | None = None
    available_flows: list[str] = Field(default_factory=list)
    nodes: list[NodeCard] = Field(default_factory=list)
    resolved: list[ResolvedNode] = Field(default_factory=list)
    plan: dict[str, Any] | None = None
    plan_synchronized: bool = False
    run: RunResult | None = None
    warnings: list[str] = Field(default_factory=list)
    error: str | None = None
    error_type: str | None = None
    traceback: str | None = None
    duration_ms: int = 0

    @field_validator("plan", mode="before")
    @classmethod
    def _check_plan_field(cls, value: Any) -> Any:
        if value is not None and not isinstance(value, dict):
            raise ValueError("plan must be a JSON object")
        return value


class PlanResult(WorkerResult):
    mode: Literal["plan"] = "plan"


class DiscoverResult(WorkerResult):
    mode: Literal["discover"] = "discover"


class ResolveResult(WorkerResult):
    mode: Literal["resolve"] = "resolve"


class ExecuteResult(WorkerResult):
    mode: Literal["execute"] = "execute"


class JobStatus(BaseModel):
    id: str
    state: Literal["queued", "running", "succeeded", "failed", "cancelled"]
    created: str
    started: str | None = None
    ended: str | None = None
    exit_code: int | None = None
    error: str | None = None
    result: WorkerResult | None = None
    log_dir: str | None = None


class JobSummary(BaseModel):
    """Finished-run metadata safe to list without returning plans or payloads."""

    id: str
    state: Literal["succeeded", "failed", "cancelled"]
    created: str
    flow_name: str | None = None
    run_id: str = ""
    log_path: str | None = None


class FileEntry(BaseModel):
    path: str
    name: str
    kind: Literal["dir", "file"]
    size: int | None = None
    mtime: float | None = None


class TreeResponse(BaseModel):
    root: str
    path: str
    entries: list[FileEntry] = Field(default_factory=list)


class FileContent(BaseModel):
    path: str
    content: str


class HealthResponse(BaseModel):
    ok: bool = True
    version: str
    project_root: str


class RootRequest(BaseModel):
    """An absolute directory to make the active project root."""

    path: str


def decode_value(value: Any, type_hint: str) -> Any:
    """Coerce a JSON value back to the Python type named by ``type_hint``."""
    hint = (type_hint or "").strip()
    if hint.endswith("Path") and value is not None:
        if isinstance(value, dict):
            raw = value.get("path")
            if raw is None:
                raise ValueError(f"cannot read {value!r} as Path")
            value = raw
        return Path(str(value)).expanduser()
    if hint in {"int", "float", "str", "bool"} and isinstance(value, str):
        text = value.strip()
        if hint == "int":
            return int(text)
        if hint == "float":
            return float(text)
        if hint == "bool":
            lowered = text.lower()
            if lowered in {"true", "1", "yes"}:
                return True
            if lowered in {"false", "0", "no", ""}:
                return False
            raise ValueError(f"cannot read {value!r} as bool")
        return text
    return value
