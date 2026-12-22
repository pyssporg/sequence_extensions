"""Domain stages and flow composition for the imaginary flow example."""

from __future__ import annotations

import json
import math
from pathlib import Path

import _support

from sequence_extensions.flow import gather, node


@node
def prepare_data(raw_path: Path, out_dir: Path, simulations: int) -> Path:
    """Write prepared data and remove owned artifacts from branches above the new count."""
    samples = _support.read_samples(Path(raw_path))
    if not samples:
        raise ValueError(f"no usable samples in {raw_path}")

    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _support.remove_stale_simulations(output_dir, simulations)
    out_path = output_dir / "prepared.json"
    out_path.write_text(
        json.dumps({"count": len(samples), "samples": samples}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return out_path


@node
def simulate(
    prepared_path: Path,
    run: int = 1,
    gain: float = 0.8,
    damping: float = 0.8,
    force_failure: bool = False,
) -> Path:
    """Apply the lag model, or fail every attempt when ``force_failure`` is true."""
    if force_failure:
        raise RuntimeError(f"forced failure for simulation {run}")

    prepared = json.loads(Path(prepared_path).read_text(encoding="utf-8"))
    alpha = min(1.0, max(0.01, 1.0 - damping))

    level = 0.0
    samples = []
    for sample in prepared["samples"]:
        level += (gain * sample["command"] - level) * alpha
        samples.append({**sample, "predicted": round(level, 6)})

    out_dir = Path(prepared_path).parent / f"simulation_{run}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "simulation.json"
    out_path.write_text(
        json.dumps(
            {
                "model": {"gain": gain, "damping": damping, "alpha": alpha},
                "samples": samples,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    return out_path


@node
def postprocess(sim_path: Path, threshold: float = 0.1) -> dict:
    """Compare prediction to measurement and write the domain verdict report."""
    simulation = json.loads(Path(sim_path).read_text(encoding="utf-8"))
    residuals = [sample["predicted"] - sample["measured"] for sample in simulation["samples"]]
    rmse = math.sqrt(sum(value * value for value in residuals) / len(residuals))
    max_error = max(abs(value) for value in residuals)

    report = {
        "count": len(residuals),
        "rmse": round(rmse, 6),
        "max_error": round(max_error, 6),
        "threshold": threshold,
        "within_tolerance": max_error <= threshold,
    }
    out_path = Path(sim_path).with_name("report.json")
    out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {**report, "report": str(out_path)}


def submit_branches(raw_path, out_dir, simulations):
    """Submit the prepare -> simulate/postprocess branches -> gather graph."""
    prepared = prepare_data(Path(raw_path), Path(out_dir), simulations)
    simulated = [simulate(prepared, run=run) for run in range(simulations)]
    reports = [postprocess(sim_path) for sim_path in simulated]
    return gather(reports)


@node(auto_resolve=True)
def expand_branches(
    raw_path: Path,
    out_dir: Path,
    simulations: int = 2,
) -> list[dict]:
    """Expand the branch graph; selectively resolving children executes their side effects."""
    return submit_branches(raw_path, out_dir, simulations)
