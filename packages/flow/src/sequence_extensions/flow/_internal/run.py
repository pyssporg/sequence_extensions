"""Run outcome value exposed by FlowExecutor.run."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

RunStatus = Literal["ok", "error", "timeout", "cancelled"]


@dataclass(frozen=True)
class Run:
    result: Any
    run_id: str
    node: str
    status: RunStatus
    log: Path | None
    duration_ms: int
    attempt: int
    started: str
    ended: str
    error: BaseException | None = None
    failed_nodes: tuple[tuple[str, ...], ...] = ()
