"""A small simulation campaign — the core flow shape.

Run::

    python packages/flow/examples/campaign.py --out /tmp/campaign
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node

CASES = {"c1": 0.82, "c2": 0.91, "c3": 0.74, "c4": 0.65}


def _write_cases(cases_dir: Path) -> list[Path]:
    cases_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, value in CASES.items():
        path = cases_dir / f"{name}.csv"
        path.write_text(f"name,value\n{name},{value}\n", encoding="utf-8")
        paths.append(path)
    return paths


def _load_case(case_path: Path) -> dict:
    name, value = case_path.read_text(encoding="utf-8").strip().splitlines()[1].split(",")
    return {"case": name, "value": float(value)}


def _write_json(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


@node(retries=1, retry_delay_seconds=0.01, timeout=5.0)
def simulate(case_path: Path, out_dir: Path) -> Path:
    marker = out_dir / "markers" / f"{case_path.stem}.failed-once"
    if not marker.exists():
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
        raise RuntimeError(f"transient failure for {case_path.name}")
    case = _load_case(case_path)
    return _write_json(
        out_dir / "sims" / f"{case_path.stem}.json",
        {"case": case["case"], "score": case["value"]},
    )


@node
def evaluate(sim_path: Path, tolerance: float) -> dict:
    sim = json.loads(sim_path.read_text(encoding="utf-8"))
    return {
        "case": sim["case"],
        "score": sim["score"],
        "passed": sim["score"] >= tolerance,
    }


@node
def summarize(payload: dict) -> dict:
    evaluations = payload["evaluations"]
    return {
        "cases": payload["cases"],
        "passed": sum(1 for evaluation in evaluations if evaluation["passed"]),
        "mean_score": round(
            sum(evaluation["score"] for evaluation in evaluations) / len(evaluations), 3
        ),
    }


@node(timeout=None)
def count_cases(cases_dir: Path) -> int:
    return len(sorted(cases_dir.glob("*.csv")))


@node
def campaign(cases_dir: Path, out_dir: Path, tolerance: float = 0.75) -> dict:
    case_count = count_cases(cases_dir)
    cases = sorted(cases_dir.glob("*.csv"))
    sims = [simulate.submit(case, out_dir) for case in cases]
    evaluations = [evaluate.submit(sim, tolerance) for sim in sims]
    return summarize.submit(gather({"evaluations": evaluations, "cases": case_count}))


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "_out" / "campaign"
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)

    cases_dir = args.out / "cases"
    _write_cases(cases_dir)
    markers = args.out / "markers"
    if markers.exists():
        for marker in markers.iterdir():
            marker.unlink()

    with FlowExecutor(max_workers=args.workers, log=args.out / "runs") as flow:
        graph = flow.construct(campaign, cases_dir, args.out, 0.75)
        run = flow.run(graph)

    summary = RunLog.summarize(run.log)
    retried = RunLog.filter(run.log, record="node", node="simulate", status="error")

    print(f"status:  {run.status}")
    print(f"result:  {run.result}")
    print(f"attempt: {run.attempt}, duration_ms: {run.duration_ms}")
    print(f"retried: {len(retried)} simulate attempts (one per case)")
    print(f"log:     {run.log}")
    print("nodes:  ", [entry["path"] for entry in summary["nodes"]])

    return {"run": run, "summary": summary, "retried": len(retried)}


if __name__ == "__main__":
    main()
