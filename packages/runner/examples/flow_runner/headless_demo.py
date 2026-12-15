"""Drive the committed ``plan.json`` through the public headless run API.

Run from the workspace root::

    python packages/runner/examples/flow_runner/headless_demo.py

The script loads the example module, selects ``campaign``, gates the committed
``flow-plan/3`` document, plans without executing, runs for real with all
scratch under the gitignored ``_out/`` beside it, and prints the
``HeadlessRun.to_dict()`` projection.
"""

from __future__ import annotations

import json
from pathlib import Path

from sequence_extensions.flow_runner.headless import (
    load_flow_module,
    require_plan_document,
    run_flow,
    select_flow,
)

HERE = Path(__file__).resolve().parent


def _shown(path: Path) -> str:
    try:
        return str(path.relative_to(HERE))
    except ValueError:
        return str(path)


def main() -> dict:
    module = load_flow_module(HERE / "flows.py")
    flow_name, _node = select_flow(module, "campaign")
    document = require_plan_document(json.loads((HERE / "plan.json").read_text(encoding="utf-8")))

    planned = run_flow(module, flow_name=flow_name, document=document, cwd=HERE, plan_only=True)
    executed = run_flow(
        module,
        flow_name=flow_name,
        document=document,
        cwd=HERE,
        log=HERE / "_out" / "runs",
    )

    projection = executed.to_dict()
    run = projection["run"]
    result = run["result"]

    print(f"flow: {flow_name}")
    print(f"plan schema: {planned.document['schema']}")
    print(f"plan nodes: {len(planned.document['nodes'])}")
    print(f"plan_only run: {planned.run}")
    print(f"run status: {run['status']}")
    print(f"result: {json.dumps(result, sort_keys=True)}")
    print(f"log: {_shown(Path(run['log']))}")
    print(f"projection keys: {', '.join(sorted(projection))}")

    return {
        "flow_name": flow_name,
        "plan_schema": planned.document["schema"],
        "plan_nodes": len(planned.document["nodes"]),
        "status": run["status"],
        "result": result,
        "log": run["log"],
    }


if __name__ == "__main__":  # pragma: no cover - script entry point
    raise SystemExit(0 if main() else 1)
