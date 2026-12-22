"""Shared caller-owned RecursivePool passed to FlowExecutor(pool=...)."""

from __future__ import annotations

from pathlib import Path

from sequence_extensions.flow import FlowExecutor
from sequence_extensions.futures import RecursivePool

from .definitions import campaign


def shared_pool_example(
    out_dir: Path,
    *,
    workers: int = 2,
    limit: int = 2,
) -> dict:
    """Reuse one caller-owned RecursivePool across two executors."""
    out_dir = Path(out_dir)
    with RecursivePool(max_workers=workers) as pool:
        with FlowExecutor(pool=pool, log=out_dir / "first") as flow:
            first = flow.run(flow.construct(flow.lazy_root(campaign, limit), expand=True))
        with FlowExecutor(pool=pool, log=out_dir / "second") as flow:
            second = flow.run(flow.construct(flow.lazy_root(campaign, limit), expand=True))
    return {
        "logs": [str(first.log), str(second.log)],
        "pool_workers": workers,
        "results": [first.result, second.result],
        "statuses": [first.status, second.status],
    }
