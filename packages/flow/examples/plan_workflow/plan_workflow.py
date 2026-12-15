"""Plan a flow before running it — inspect, override, export, and load.

Run::

    python packages/flow/examples/plan_workflow/plan_workflow.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, RunLog, gather, node

CASES = {"alpha": "ab", "beta": "abcd", "gamma": "abcdef"}


def _write_cases(cases_dir: Path) -> list[Path]:
    cases_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, text in CASES.items():
        path = cases_dir / f"{name}.txt"
        path.write_text(text, encoding="utf-8")
        paths.append(path)
    return paths


def _write_json(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


@node
def score(case: Path, scale: float = 1.0) -> dict:
    text = case.read_text(encoding="utf-8")
    return {"case": case.stem, "score": round(len(text) * scale, 3)}


@node
def total(scores: list) -> dict:
    return {"count": len(scores), "total": round(sum(s["score"] for s in scores), 3)}


@node
def campaign(cases_dir: Path) -> dict:
    cases = sorted(cases_dir.glob("*.txt"))
    scores = [score.submit(case) for case in cases]
    return total.submit(gather(scores))


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    default_out = Path(__file__).resolve().parent / "artifacts"
    try:
        default_out = default_out.relative_to(Path.cwd())
    except ValueError:
        pass
    parser.add_argument("--out", type=Path, default=default_out)
    args = parser.parse_args(argv)
    cases_dir = args.out / "cases"
    _write_cases(cases_dir)

    with FlowExecutor(log=args.out / "logs", fixed_clock=True) as flow:
        graph = flow.construct(campaign, cases_dir)
        document = flow.export(graph)
        print(f"nodes:     {[entry['name'] for entry in document['nodes']]}")
        _write_json(args.out / "plan.json", document)
        empty = flow.export(graph)
        _write_json(args.out / "plan.inspection.json", empty)

        # Override one occurrence through its node identity, then export values.
        first_score = graph.find("score", instance=1)
        flow.override(graph, first_score, params={"scale": 2.0})
        overridden = flow.export(graph, values=True)
        _write_json(args.out / "plan.override.json", overridden)
        run = flow.run(graph)

        loaded_graph = flow.construct(campaign, plan=args.out / "plan.json")
        loaded_run = flow.run(loaded_graph)

    print(f"status:  {run.status}")
    print(f"result:  {run.result}")
    print(f"log:     {run.log}")
    print("records: ", len(list(RunLog.records(run.log))))

    return {
        "document": document,
        "overridden": overridden,
        "run": run,
        "loaded_run": loaded_run,
    }


if __name__ == "__main__":
    main()
