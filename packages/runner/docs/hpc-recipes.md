# Larger workflows — shell, CI, and embedding

Two ways to drive the engine from outside its own code — a shell or pipeline on
the CLI, or an embedding application on the library. The CLI surface is in the
[runner reference](reference.md) and node policy in the
[flow reference](/packages/flow/docs/reference.md); the simulator recipe below
is the canonical subprocess pattern behind these pipelines.

## From a shell or pipeline

`flow-runner` fits make, CI, cron, and batch scripts: one command, no driver script per run, and the outcome lands in the exit code.

```make
# Makefile — one target per plan
campaign:
	flow-runner plans/nightly.json --module mypackage.flows --flow campaign

report:
	flow-runner plans/report.json --module mypackage.flows --flow report
```

```yaml
# .github/workflows/campaign.yml — run, gate on the exit code, keep the log
- run: pip install .
- run: flow-runner plans/ci.json --module mypackage.flows --flow campaign --log artifacts/runs
- uses: actions/upload-artifact@v4
  if: always()                    # archive the log even when the run fails
  with:
    name: run-log
    path: artifacts/runs/
```

The pipeline picks the plan file, so one plan per environment keeps runs apart:

```
plans/
├── ci.json        # small pools, log into artifacts/
├── nightly.json   # more retries, longer timeouts
└── report.json    # other options and inputs
```

- **Branch on the exit code**: `0` success, `1` the run raised, `2` usage or config error — cron, CI, and SLURM see the same codes.
- **Fail before the first node**: a bad plan (invalid JSON, wrong schema, a plan that does not fit the module) fails with exit 2; nothing has run yet.
- **The log is the artifact**: `--log DIR` puts the JSON-lines file where the pipeline collects it; the account line (status, duration, log path) names it.
- **Look before you run**: `--list` shows the nodes in the module with their docstrings; `--flow NAME` selects the root.
- **Varying inputs per invocation** means one plan per variant — values come from the document, there is no `--set` flag. Edit the plan, re-export, or run it with a different file.
- **Flow selection stays external**: the same plan can run a module's root through `--flow`, because the document does not store it.
- **Store logs as golden files**: run the same flow through a `FlowExecutor(fixed_clock=True)` from host code; an identical run produces a byte-identical log (pinned run id, pinned timing, canonical record and nested-key order, strict JSON) — commit it, and re-running the pipeline leaves git clean. Fixed runs are exclusive, so generate reference files sequentially.

## Embedded in an application

The engine is a library: no service to run, no threads started at import, no dependencies beyond Python. Use a `FlowExecutor` where the run belongs: `lazy_root` creates the root handle, `construct` builds the graph, and `run` returns the `Run` carrying the verdict.

```python
# app.py
from sequence_extensions.flow import FlowExecutor

from mypackage.flows import campaign

with FlowExecutor(log="runs") as flow:
    run = flow.run(flow.construct(flow.lazy_root(campaign, cases_dir="cases"), expand=True))
if run.status != "ok":
    raise RuntimeError(f"campaign failed, see {run.log}")
archive(run.log)  # keep the JSONL beside app data
```

- **No global state, no import-order constraint**: executor settings travel with the `FlowExecutor`; two runs can use different pools/logs/summaries in the same process.
- **Scoped by construction**: per-tenant or per-request settings are just different `FlowExecutor` values — there is no `configure()` to leak into the next caller.
- **Quiet when unwanted**: `FlowExecutor(log=None)` disables run logging — tests and short-lived jobs keep the disk clean.
- **Determinism holds**: executor settings never enter run-log records, so identical code and inputs still diff identical.
- **Failures carry the account**: `run` raises with `.run` attached, so a host can log the status, duration, and log path while still propagating the exception.
- Nodes needing open connections or custom objects are called directly like this; the runner is the convenience for JSON-shaped inputs.

## Wrapping an external simulator (recipe)

The engine is deliberately stdlib-only: no subprocess helpers, no FMI bindings, no HPC client. A real `simulate` (an FMI co-simulation, a Modelica tool, a command-line solver) is yours to write. This is the canonical pattern — a **recipe, not a dependency**.

1. **Run the tool with `subprocess.run` and a `timeout`.** The tool is a black box; its contract is the command line, the exit code, and the files it writes. `subprocess.run(..., timeout=...)` kills a hung tool at the process level — the layer a node `timeout=` cannot reach.
2. **Map a non-zero exit to an exception.** Raise `RuntimeError`; the node fails, the run log records it, and `retries=` / the run's failure handling take over.
3. **Return a `Path`, not the payload.** The run log serializes it as path plus sha256; downstream nodes receive the path by value.
4. **Stay deterministic.** Same inputs, same command line, same output bytes — the log then proves it.

```python
import subprocess
from pathlib import Path

from sequence_extensions.flow import FlowExecutor, gather, node


@node(retries=2, retry_delay_seconds=5.0, timeout=330.0)
def simulate(model: str, stop_time: float, out_dir: Path) -> Path:
    """Run the external solver; returns the result file path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = ["solver", "--model", model, "--stop-time", repr(stop_time), "--out", str(out_dir)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300.0)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"solver timed out after {exc.timeout}s") from exc
    if proc.returncode != 0:
        raise RuntimeError(f"solver exited {proc.returncode}: {proc.stderr.strip()}")
    return out_dir / "result.csv"


@node
def campaign(model: str, stop_times: list, workdir: Path) -> list:
    futures = [
        simulate(model, stop_time, workdir / f"case_{i}")
        for i, stop_time in enumerate(stop_times)
    ]
    return gather(futures)


with FlowExecutor(log="runs") as flow:
    run = flow.run(flow.construct(flow.lazy_root(campaign, model, stop_times, workdir), expand=True))
```

Use both timeouts: the subprocess timeout kills the tool; the node `timeout=` bounds that node's own attempt and gives each retry a fresh limit (it abandons the attempt and retries — see the mechanics above). Put `timeout=` on every step that may hang (for example `simulate`), because a composite's timeout does not bound its returned children.

### HPC (SLURM) variant

The batch scheduler is the orchestrator; the engine's job is to speak it. The same recipe with `sbatch` in place of a direct run:

```python
@node(retries=2, timeout=7200.0)
def submit_job(script: Path) -> str:
    proc = subprocess.run(
        ["sbatch", "--parsable", str(script)], capture_output=True, text=True, timeout=60
    )
    if proc.returncode != 0:
        raise RuntimeError(f"sbatch failed: {proc.stderr.strip()}")
    return proc.stdout.strip()  # job id


@node(retries=1000, retry_delay_seconds=60.0)
def wait_for_job(job_id: str) -> str:
    proc = subprocess.run(
        ["sacct", "-j", job_id, "--format=State", "--noheader"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    state = proc.stdout.split()[-1] if proc.stdout.strip() else "PENDING"
    if state in ("COMPLETED",):
        return state
    if state in ("FAILED", "CANCELLED", "TIMEOUT", "OUT_OF_MEMORY"):
        raise RuntimeError(f"slurm job {job_id} ended {state}")
    raise RuntimeError(f"job {job_id} still {state}")  # retried until done
```

A polling node with `retries` large and `retry_delay_seconds` matching the poll interval is one line of policy — no scheduler adapter in the engine.
