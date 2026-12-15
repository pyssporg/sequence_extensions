"""Internal option and signature helpers for the flow engine."""

from __future__ import annotations

import inspect
import math

DEFAULT_LOG_DIR = "runs"
DEFAULT_MAX_WORKERS = 16


class _Unset:
    __slots__ = ()

    def __repr__(self) -> str:
        return "UNSET"

    def __reduce__(self):
        return (_get_unset, ())


def _get_unset() -> _Unset:
    return UNSET


UNSET = _Unset()


def _check_int(value, name: str, *, minimum: int | None = None) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")


def _check_number(value, name: str, *, minimum=None) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")


def _check_bool(value, name: str) -> None:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be true or false, got {value!r}")


def _check_str(value, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


def validate_node_policy(retries=UNSET, retry_delay_seconds=UNSET, timeout=UNSET) -> None:
    if retries is not UNSET:
        _check_int(retries, "retries", minimum=0)
    if retry_delay_seconds is not UNSET:
        _check_number(retry_delay_seconds, "retry_delay_seconds", minimum=0)
    if timeout is not UNSET and timeout is not None:
        _check_number(timeout, "timeout")
        if timeout <= 0:
            raise ValueError(f"timeout must be > 0, got {timeout}")


def signature_parameters(sig) -> list[tuple[str, inspect.Parameter, str]]:
    out = []
    for name, p in sig.parameters.items():
        if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            continue
        annotation = p.annotation
        ann = (
            getattr(annotation, "__name__", str(annotation))
            if annotation is not inspect.Parameter.empty
            else ""
        )
        out.append((name, p, ann))
    return out
