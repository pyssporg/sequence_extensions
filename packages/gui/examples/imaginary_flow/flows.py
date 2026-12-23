"""Two discoverable roots for the imaginary prepare/simulate/post-process experiment.

``pipeline`` runs the default fan-out. ``inspect_pipeline`` exposes an
auto-resolving exploration for selective inspection. The public ``stages.py`` module
contains the domain nodes and graph composition, while discovery exposes only
these two roots.

Run the default flow with::

    PYTHONPATH=. flow-runner plan.json --module flows --flow pipeline --log _out/runs

The model is a first-order lag driven by a command signal and compared against
the measured reference in the raw data.
"""

from __future__ import annotations

from pathlib import Path

import stages

from sequence_extensions.flow import node


@node
def pipeline(
    raw_path: Path = "data/raw_measurements.csv",
    out_dir: Path = "_out",
    simulations: int = 2,
) -> list[dict]:
    """Prepare once, fan out ``simulations`` branches, and gather their domain reports."""
    return stages.submit_branches(raw_path, out_dir, simulations)


@node
def inspect_pipeline(
    raw_path: Path = "data/raw_measurements.csv",
    out_dir: Path = "_out",
    simulations: int = 2,
) -> list[dict]:
    """Submit inspection exploration without executing preparation or simulation stages.

    Resolving only ``expand_branches`` expands the graph without a run log or stage artifacts.
    Resolving a ``simulate`` occurrence also executes ``prepare_data`` and that occurrence,
    writing their artifacts under ``out_dir`` without a run log.
    """
    return stages.expand_branches(raw_path, out_dir, simulations)
