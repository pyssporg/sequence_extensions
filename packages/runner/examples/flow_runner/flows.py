"""Nodes driven by ``plan.json`` — the plan-file flow-runner example.

The runner imports this module, discovers the ``@node`` functions, and restores
the real root named by the committed ``flow-plan/4`` document (``campaign``).
The plan carries the known frontier, root inputs, occurrence identities and
policies, argument and gather edges, and returned relationships. ``--flow`` is
optional and must match that root when supplied.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from sequence_extensions.flow import gather, node


def _load_case(case_path: Path) -> dict:
    name, value = case_path.read_text(encoding="utf-8").strip().splitlines()[1].split(",")
    return {"case": name, "value": float(value)}


def _clear_markers(out_dir: Path) -> None:
    for marker in (out_dir / "markers").glob("*.failed-once"):
        marker.unlink(missing_ok=True)


def _case_paths(cases_dir: Path) -> list[Path]:
    return sorted(cases_dir.glob("*.csv"))


@node(retries=1)
def simulate(case_path: Path, out_dir: Path) -> Path:
    """Double the case value; fail once per case and run to exercise retries."""
    marker = out_dir / "markers" / f"{case_path.stem}.failed-once"
    if not marker.exists():
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
        time.sleep(0.5)
        raise RuntimeError(f"transient failure for {case_path.name}")

    time.sleep(0.5)
    case = _load_case(case_path)
    out_path = out_dir / "sims" / f"{case_path.stem}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"case": case["case"], "value": case["value"] * 2}, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return out_path


@node
def evaluate(sim_path: Path, tolerance: float) -> dict:
    """Compare one simulated value to the tolerance."""
    sim = json.loads(sim_path.read_text(encoding="utf-8"))
    return {"case": sim["case"], "value": sim["value"], "passed": sim["value"] >= tolerance}


@node
def summarize(evaluations: list[dict]) -> dict:
    """Fan in the evaluations into one verdict."""
    return {
        "cases": len(evaluations),
        "passed": sum(1 for evaluation in evaluations if evaluation["passed"]),
        "mean": round(sum(evaluation["value"] for evaluation in evaluations) / len(evaluations), 3),
    }


@node
def campaign(cases_dir: Path, out_dir: Path = "out", tolerance: float = 1.5) -> dict:
    """Run every case through simulate and evaluate; return one verdict."""
    cases_dir = Path(cases_dir)
    out_dir = Path(out_dir)
    _clear_markers(out_dir)
    cases = _case_paths(cases_dir)
    sims = [simulate(case, out_dir) for case in cases]
    evaluations = [evaluate(sim, tolerance) for sim in sims]
    return summarize(gather(evaluations))
