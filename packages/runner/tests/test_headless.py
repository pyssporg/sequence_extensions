"""Headless run API: module loading, selection, the gate, and the run unit."""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

from sequence_extensions.flow import FlowExecutor, RunLog
from sequence_extensions.flow._internal.planning.resolution import PlanError
from sequence_extensions.flow_runner import headless as headless_api
from sequence_extensions.flow_runner.headless import (
    HeadlessInspection,
    HeadlessRun,
    load_flow_module,
    require_plan_document,
    resolve_flow,
    run_flow,
    select_flow,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))

REPO_ROOT = Path(__file__).resolve().parents[3]
RUNNER_FLOWS = REPO_ROOT / "packages" / "runner" / "tests" / "runner" / "flows.py"

ONE_NODE = """\
from sequence_extensions.flow import node

@node
def solo():
    \"\"\"Return seven.\"\"\"
    return 7
"""


def write_module(tmp_path: Path, name: str, body: str) -> Path:
    path = tmp_path / name
    path.write_text(body, encoding="utf-8")
    return path


# ---------------------------------------------------------------- #
# Module loading
# ---------------------------------------------------------------- #
def test_loads_a_dotted_module():
    module = load_flow_module("runner.flows")

    assert module.__name__ == "runner.flows"
    assert module.echo.__node__ == "echo"


def test_loads_a_py_file_by_path():
    module = load_flow_module(RUNNER_FLOWS)

    assert module.__name__.startswith("_flow_runner_")
    assert module.echo.__node__ == "echo"


def test_loads_a_package_directory(tmp_path):
    package = tmp_path / "flowpkg"
    package.mkdir()
    (package / "__init__.py").write_text(ONE_NODE, encoding="utf-8")

    try:
        module = load_flow_module(package)
    finally:
        sys.modules.pop("flowpkg", None)

    assert module.__name__ == "flowpkg"
    assert select_flow(module)[0] == "solo"


def test_rejects_a_non_py_file(tmp_path):
    notes = write_module(tmp_path, "notes.txt", "not python\n")

    with pytest.raises(ValueError, match="flow file must be a .py file"):
        load_flow_module(notes)


def test_missing_file_names_the_path(tmp_path):
    missing = tmp_path / "missing.py"

    with pytest.raises(FileNotFoundError, match="flow module not found"):
        load_flow_module(missing)


# ---------------------------------------------------------------- #
# Selection
# ---------------------------------------------------------------- #
def test_selects_the_only_node(tmp_path):
    module = load_flow_module(write_module(tmp_path, "solo.py", ONE_NODE))

    name, fn = select_flow(module)

    assert name == "solo"
    assert fn.__node__ == "solo"


def test_selects_one_node_by_name():
    module = load_flow_module("runner.flows")

    name, fn = select_flow(module, "bump")

    assert name == "bump"
    assert fn.__node__ == "bump"


def test_ambiguous_selection_lists_available_flows():
    module = load_flow_module("runner.flows")

    with pytest.raises(
        ValueError, match="no flow selected; 4 available: bump, double, echo, failing"
    ):
        select_flow(module)


def test_unknown_flow_names_the_module_and_alternatives():
    module = load_flow_module("runner.flows")

    with pytest.raises(
        ValueError,
        match="no flow 'nope' in module 'runner.flows'; available: bump, double, echo, failing",
    ):
        select_flow(module, "nope")


# ---------------------------------------------------------------- #
# The plan-schema gate
# ---------------------------------------------------------------- #
def test_require_plan_document_returns_the_same_object():
    current = {"schema": "flow-plan/4"}
    assert require_plan_document(current) is current
    with pytest.raises(ValueError, match="unsupported plan schema 'flow-plan/3'"):
        require_plan_document({"schema": "flow-plan/3"})


def test_require_plan_document_rejects_another_schema():
    with pytest.raises(ValueError, match="unsupported plan schema 'flow-plan/2'"):
        require_plan_document({"schema": "flow-plan/2"})


# ---------------------------------------------------------------- #
# run_flow: plan only
# ---------------------------------------------------------------- #
def test_plan_only_returns_a_document_without_a_run(tmp_path):
    module = write_module(tmp_path, "solo.py", ONE_NODE)

    headless = run_flow(module, flow_name="solo", plan_only=True, log=tmp_path / "logs")

    assert isinstance(headless, HeadlessRun)
    assert dataclasses.is_dataclass(headless)
    with pytest.raises(dataclasses.FrozenInstanceError):
        headless.flow_name = "other"
    assert headless.flow_name == "solo"
    assert headless.plan["schema"] == "flow-plan/4"
    assert headless.run is None
    assert not (tmp_path / "logs").exists()
    assert headless.to_dict() == {
        "flow_name": "solo",
        "plan": headless.plan,
        "run": None,
    }


# ---------------------------------------------------------------- #
# run_flow: overrides
# ---------------------------------------------------------------- #
def test_overrides_are_applied_in_order():
    fresh = run_flow(
        "runner.flows",
        flow_name="echo",
        root_inputs={"value": 1, "factor": 1},
        plan_only=True,
    ).plan

    edited = run_flow(
        "runner.flows",
        flow_name="echo",
        document=fresh,
        overrides=[
            {"parameters": [{"name": "value", "value": 4}]},
            {"parameters": [{"name": "value", "value": 5}]},
        ],
        plan_only=True,
    ).plan

    root = {entry["name"]: entry["value"] for entry in edited["parameters"]}

    assert root["value"] == 5
    # The supplied document was not mutated.
    original = {entry["name"]: entry["value"] for entry in fresh["parameters"]}
    assert original["value"] == 1


def test_plan_overrides_reject_executor_options():
    fresh = run_flow(
        "runner.flows",
        flow_name="echo",
        root_inputs={"value": 1, "factor": 2},
        plan_only=True,
    ).plan

    with pytest.raises(ValueError, match="unsupported override key"):
        run_flow(
            "runner.flows",
            flow_name="echo",
            document=fresh,
            overrides=[{"options": {"max_workers": 4}}],
            plan_only=True,
        )


# ---------------------------------------------------------------- #
# run_flow: cwd
# ---------------------------------------------------------------- #
def test_cwd_is_entered_and_restored(tmp_path):
    write_module(
        tmp_path,
        "probe.py",
        "from pathlib import Path\n"
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def where():\n"
        "    return str(Path.cwd())\n",
    )
    previous = Path.cwd()

    headless = run_flow("probe.py", flow_name="where", cwd=tmp_path, log=tmp_path / "logs")

    assert Path(headless.run.result) == tmp_path.resolve()
    assert Path.cwd() == previous


def test_cwd_is_restored_when_selection_fails(tmp_path):
    module = write_module(tmp_path, "solo.py", ONE_NODE)
    previous = Path.cwd()

    with pytest.raises(ValueError, match="no flow 'missing'"):
        run_flow(module, flow_name="missing", cwd=tmp_path)

    assert Path.cwd() == previous


def test_accepts_a_loaded_module_without_reimporting(tmp_path, monkeypatch):
    path = write_module(tmp_path, "solo.py", ONE_NODE)
    module = load_flow_module(path)

    def refuse(_source):
        raise AssertionError("run_flow re-imported an already-loaded module")

    monkeypatch.setattr(headless_api, "load_flow_module", refuse)

    headless = run_flow(module, flow_name="solo", log=tmp_path / "logs")

    assert headless.run.result == 7


# ---------------------------------------------------------------- #
# run_flow: projection
# ---------------------------------------------------------------- #
def test_to_dict_projects_flow_plan_and_run(tmp_path):
    logs = tmp_path / "logs"

    headless = run_flow(
        "runner.flows",
        flow_name="echo",
        root_inputs={"value": 2, "factor": 3},
        log=logs,
    )

    projected = headless.to_dict()
    assert set(projected) == {"flow_name", "plan", "run"}
    assert projected["flow_name"] == "echo"
    assert projected["plan"]["schema"] == "flow-plan/4"

    run = projected["run"]
    assert set(run) == {
        "status",
        "result",
        "run_id",
        "node",
        "duration_ms",
        "attempt",
        "started",
        "ended",
        "log",
        "error",
        "failed_nodes",
    }
    assert run["status"] == "ok"
    assert run["result"] == 6
    assert run["node"] == "echo"
    assert run["error"] is None
    assert run["failed_nodes"] == []
    assert Path(run["log"]).exists()


def test_result_is_projected_through_the_json_safe_projection(tmp_path):
    module = write_module(
        tmp_path,
        "shapes.py",
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def shapes():\n"
        "    return {'items': {3, 1, 2}}\n",
    )

    headless = run_flow(module, flow_name="shapes", log=tmp_path / "logs")

    assert headless.to_dict()["run"]["result"] == {"items": [1, 2, 3]}


# ---------------------------------------------------------------- #
# Import failures, root-input documents, overrides, and projection
# ---------------------------------------------------------------- #
def test_load_reports_directory_and_file_exec_failures(tmp_path):
    package = tmp_path / "badpkg"
    package.mkdir()
    (package / "__init__.py").write_text("raise RuntimeError('import boom')\n", encoding="utf-8")
    try:
        with pytest.raises(ImportError, match="cannot import module"):
            load_flow_module(package)
    finally:
        sys.modules.pop("badpkg", None)

    bad_file = write_module(tmp_path, "broken.py", "raise RuntimeError('exec boom')\n")
    import hashlib

    synthetic = "_flow_runner_" + hashlib.sha256(str(bad_file.resolve()).encode()).hexdigest()[:12]
    with pytest.raises(ImportError, match="cannot import module"):
        load_flow_module(bad_file)
    assert synthetic not in sys.modules


def test_load_rejects_a_file_without_a_module_spec(tmp_path, monkeypatch):
    solo = write_module(tmp_path, "solo.py", ONE_NODE)
    monkeypatch.setattr(
        headless_api.importlib.util,
        "spec_from_file_location",
        lambda *_args, **_kwargs: None,
    )
    with pytest.raises(ImportError, match="cannot load Python module"):
        load_flow_module(solo)


def test_root_inputs_with_a_plan_parameter_build_the_document(tmp_path):
    module = write_module(
        tmp_path,
        "root_inputs.py",
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def flow_root(plan, plain, typed: int = 1, text: 'str' = 'a'):\n"
        "    return {'plan': plan, 'plain': plain, 'typed': typed, 'text': text}\n",
    )
    headless = run_flow(
        module,
        flow_name="flow_root",
        root_inputs={"plan": 3, "plain": 4, "typed": 5, "text": "b"},
        log=tmp_path / "logs",
    )
    assert headless.run.result == {"plan": 3, "plain": 4, "typed": 5, "text": "b"}


def test_root_inputs_with_plan_parameter_reject_unknown_input(tmp_path):
    module = write_module(
        tmp_path,
        "root_inputs.py",
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def flow_root(plan, plain):\n"
        "    return plan + plain\n",
    )
    with pytest.raises(ValueError, match="invalid root inputs"):
        run_flow(
            module,
            flow_name="flow_root",
            root_inputs={"plan": 1, "plain": 2, "tag": "x"},
            plan_only=True,
        )


def test_variadic_root_is_rejected_by_current_structural_export(tmp_path):
    module = write_module(
        tmp_path,
        "root_inputs.py",
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def flow_root(plan, **extra):\n"
        "    return {'plan': plan, 'extra': extra}\n",
    )

    with pytest.raises(ValueError, match="variadic parameters are not portable"):
        run_flow(
            module,
            flow_name="flow_root",
            root_inputs={"plan": 1, "tag": "x"},
            log=tmp_path / "logs",
        )


def test_node_override_by_path_instance_and_by_name():
    fresh = resolve_flow(
        "runner.flows",
        flow_name="double",
        root_inputs={"values": [1, 2]},
        target={"name": "double", "path": ["double"], "instance": 1},
    ).plan
    edited = run_flow(
        "runner.flows",
        flow_name="double",
        document=fresh,
        overrides=[
            {
                "nodes": [
                    {
                        "name": "bump",
                        "path": ["double", "bump"],
                        "instance": 2,
                        "policy": {"retries": 1},
                    }
                ]
            }
        ],
        plan_only=True,
        expand_auto=False,
    ).plan
    target = next(n for n in edited["overrides"] if n["name"] == "bump" and n["instance"] == 2)
    assert target["policy"]["retries"] == 1

    echo_plan = run_flow(
        "runner.flows",
        flow_name="echo",
        root_inputs={"value": 2, "factor": 3},
        plan_only=True,
    ).plan
    edited_echo = run_flow(
        "runner.flows",
        flow_name="echo",
        document=echo_plan,
        overrides=[{"nodes": [{"name": "echo", "params": [{"name": "value", "value": 9}]}]}],
        plan_only=True,
    ).plan
    params = {entry["name"]: entry["value"] for entry in edited_echo["parameters"]}
    assert params["value"] == 9


def test_node_override_toggles_auto_resolve():
    fresh = resolve_flow(
        "runner.flows",
        flow_name="double",
        root_inputs={"values": [1, 2]},
        target={"name": "double", "path": ["double"], "instance": 1},
    ).plan
    target = next(node for node in fresh["nodes"] if node["name"] == "bump")
    assert target["auto_resolve"] is False

    edited = run_flow(
        "runner.flows",
        flow_name="double",
        document=fresh,
        overrides=[
            {
                "nodes": [
                    {
                        "name": "bump",
                        "path": ["double", "bump"],
                        "instance": 1,
                        "auto_resolve": True,
                    }
                ]
            }
        ],
        plan_only=True,
        expand_auto=False,
    ).plan
    targets = {
        node["instance"]: node["auto_resolve"]
        for node in edited["overrides"]
        if node["name"] == "bump"
    }
    assert targets == {1: True}


@pytest.mark.parametrize(
    ("overrides", "match"),
    [
        ([123], "override must be a mapping"),
        ([{"parameters": [{"name": "value"}]}], "root parameter override needs name and value"),
        ([{"nodes": [42]}], "node override must be a mapping"),
        ([{"nodes": [{"name": "echo", "bogus": 1}]}], "unknown node override key"),
        ([{"nodes": [{"name": ""}]}], "node override needs a node name"),
        (
            [{"nodes": [{"name": "echo", "path": ["echo"]}]}],
            "must provide both 'path' and 'instance'",
        ),
        (
            [{"nodes": [{"name": "echo", "params": [{"name": "value"}]}]}],
            "node parameter override needs name and value",
        ),
        (
            [{"nodes": [{"name": "echo", "policy": "fast"}]}],
            "policy override for node 'echo' must be a mapping",
        ),
        (
            [{"nodes": [{"name": "echo", "auto_resolve": "yes"}]}],
            "auto_resolve must be a boolean",
        ),
    ],
)
def test_override_validation_refusals(overrides, match):
    fresh = run_flow(
        "runner.flows",
        flow_name="echo",
        root_inputs={"value": 2},
        plan_only=True,
    ).plan
    with pytest.raises(ValueError, match=match):
        run_flow(
            "runner.flows",
            flow_name="echo",
            document=fresh,
            overrides=overrides,
            plan_only=True,
        )


AUTO_FLOW = """\
from sequence_extensions.flow import node
from sequence_extensions.flow import gather

@node(auto_resolve=True)
def prepare(case):
    return {"case": case}

@node(auto_resolve=True)
def expand(limit):
    return gather([prepare(f"c{i}") for i in range(limit)])

@node(auto_resolve=True)
def campaign(limit):
    return expand(limit)
"""

CHOSEN_FLOW = """\
from sequence_extensions.flow import node
from sequence_extensions.flow import gather

@node
def leaf(value):
    return value * 2

@node
def campaign():
    return gather([leaf(1), leaf(2)])
"""

DESCENDANT_FLOW = """\
from sequence_extensions.flow import node
from sequence_extensions.flow import gather

@node
def leaf(value, factor=1):
    return value * factor

@node
def expand():
    return gather([leaf(1), leaf(2)])

@node
def campaign():
    return expand()
"""


# ---------------------------------------------------------------- #
# resolve_flow: frontier, chosen occurrence, descendants, validation
# ---------------------------------------------------------------- #
def test_resolve_flow_resolves_auto_resolve_frontier_with_snapshots(tmp_path):
    module = write_module(tmp_path, "auto_flow.py", AUTO_FLOW)

    inspection = resolve_flow(module, flow_name="campaign", root_inputs={"limit": 2})

    assert isinstance(inspection, HeadlessInspection)
    assert dataclasses.is_dataclass(inspection)
    with pytest.raises(dataclasses.FrozenInstanceError):
        inspection.flow_name = "other"
    assert inspection.flow_name == "campaign"
    assert inspection.plan["schema"] == "flow-plan/4"
    by_identity = {(node["name"], node["instance"]): node for node in inspection.nodes}
    assert set(by_identity) == {
        ("campaign", 1),
        ("expand", 1),
        ("prepare", 1),
        ("prepare", 2),
        ("gather", 1),
    }
    assert by_identity[("campaign", 1)]["provisional"] is False
    assert by_identity[("expand", 1)]["provisional"] is False
    assert by_identity[("expand", 1)]["value"] is None
    assert by_identity[("prepare", 1)]["provisional"] is True
    assert by_identity[("prepare", 1)]["value"] == {"case": "c0"}
    assert by_identity[("prepare", 2)]["provisional"] is True
    assert by_identity[("prepare", 2)]["value"] == {"case": "c1"}
    assert by_identity[("prepare", 1)]["path"] == ["campaign", "expand", "prepare"]
    assert inspection.to_dict() == {
        "flow_name": "campaign",
        "plan": inspection.plan,
        "nodes": inspection.nodes,
    }


def test_resolve_flow_resolves_one_occurrence_and_leaves_siblings_unresolved(tmp_path):
    module = write_module(tmp_path, "chosen_flow.py", CHOSEN_FLOW)
    opened = resolve_flow(
        module,
        flow_name="campaign",
        target={"name": "campaign", "path": ["campaign"], "instance": 1},
    )

    inspection = resolve_flow(
        module,
        document=opened.plan,
        target={"name": "leaf", "path": ["campaign", "leaf"], "instance": 2},
    )

    by_identity = {(node["name"], node["instance"]): node for node in inspection.nodes}
    assert by_identity[("leaf", 1)]["provisional"] is False
    assert by_identity[("leaf", 1)]["value"] is None
    assert by_identity[("leaf", 2)]["provisional"] is True
    assert by_identity[("leaf", 2)]["value"] == 4
    assert by_identity[("leaf", 2)]["path"] == ["campaign", "leaf"]


def test_resolve_flow_applies_descendant_override_to_restored_occurrence(tmp_path):
    module = write_module(tmp_path, "descendant_flow.py", DESCENDANT_FLOW)
    leaf_path = ["campaign", "expand", "leaf"]

    opened = resolve_flow(
        module,
        flow_name="campaign",
        target={"name": "campaign", "path": ["campaign"], "instance": 1},
    )
    enlarged = resolve_flow(
        module,
        document=opened.plan,
        target={"name": "expand", "path": ["campaign", "expand"], "instance": 1},
    )
    assert ("leaf", 1) in {(node["name"], node["instance"]) for node in enlarged.nodes}

    resolved = resolve_flow(
        module,
        document=enlarged.plan,
        overrides=[
            {
                "nodes": [
                    {
                        "name": "leaf",
                        "path": leaf_path,
                        "instance": 1,
                        "params": [{"name": "factor", "value": 10}],
                    }
                ]
            }
        ],
        target={"name": "leaf", "path": leaf_path, "instance": 1},
    )

    by_identity = {(node["name"], node["instance"]): node for node in resolved.nodes}
    assert by_identity[("leaf", 1)]["provisional"] is True
    assert by_identity[("leaf", 1)]["value"] == 10
    assert by_identity[("leaf", 2)]["provisional"] is False
    assert by_identity[("leaf", 2)]["value"] is None
    plan_leaf = next(
        entry
        for entry in resolved.plan["nodes"]
        if entry["name"] == "leaf" and entry["instance"] == 1
    )
    factor = next(param for param in plan_leaf["params"] if param["name"] == "factor")
    assert factor["value"] == 10


@pytest.mark.parametrize(
    ("target", "match"),
    [
        ({"name": "leaf", "bogus": 1}, "unknown target key"),
        ({"name": "leaf", "path": ["campaign", "leaf"]}, "must provide both 'path' and 'instance'"),
        ({"name": "leaf", "instance": 1}, "must provide both 'path' and 'instance'"),
        ({"name": ""}, "target needs a node name"),
        ({"name": "missing"}, "unknown node 'missing'"),
        (
            {"name": "missing", "path": ["campaign", "missing"], "instance": 1},
            "unknown node 'missing'",
        ),
        (
            {"name": "leaf", "path": "campaign", "instance": 1},
            "path must be a list of strings",
        ),
        (
            {"name": "leaf", "path": [1], "instance": 1},
            "path must be a list of strings",
        ),
        (
            {"name": "leaf", "path": ["campaign", "leaf"], "instance": 0},
            "instance must be a positive integer",
        ),
        (
            {"name": "leaf", "path": ["campaign", "leaf"], "instance": True},
            "instance must be a positive integer",
        ),
    ],
)
def test_resolve_flow_target_validation_refusals(tmp_path, target, match):
    module = write_module(tmp_path, "chosen_flow.py", CHOSEN_FLOW)

    with pytest.raises(ValueError, match=match) as excinfo:
        resolve_flow(module, flow_name="campaign", target=target)

    assert excinfo.value.flow_name == "campaign"


def test_json_projection_handles_special_values_and_cycles(tmp_path):
    module = write_module(
        tmp_path,
        "special.py",
        "from pathlib import Path\n"
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def shapes():\n"
        "    cycle = []\n"
        "    cycle.append(cycle)\n"
        "    class Weird:\n"
        "        def __str__(self):\n"
        "            return 'weird!'\n"
        "    return {'nan': float('nan'), 'inf': float('inf'),\n"
        "            'ninf': float('-inf'), 'path': Path('a/b'),\n"
        "            'bytes': b'hi', 'bytearray': bytearray(b'yo'),\n"
        "            'cycle': cycle, 'weird': Weird()}\n",
    )
    result = run_flow(module, flow_name="shapes", log=tmp_path / "logs").to_dict()["run"]["result"]
    assert result["nan"] == {"float": "nan"}
    assert result["inf"] == {"float": "inf"}
    assert result["ninf"] == {"float": "-inf"}
    assert result["path"] == "a/b"
    assert result["bytes"] == "hi" and result["bytearray"] == "yo"
    assert result["cycle"] == [{"type": "list", "cycle": True}]
    assert result["weird"] == "weird!"


# ---------------------------------------------------------------- #
# flow-plan/4 structural preparation, Resolve, and fresh execution
# ---------------------------------------------------------------- #
def _v4_document(module, flow_name, root_inputs=None, *, compose=False):
    _, fn = select_flow(module, flow_name)
    with FlowExecutor(log=None) as flow:
        handle = flow.lazy_root(fn, **dict(root_inputs or {}))
        graph = flow.construct(handle, expand=False)
        if compose:
            flow.resolve(graph, graph._root)
        return flow.export_plan(graph)


def test_v4_document_selects_real_root_and_rejects_mismatch_before_bodies(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "selection.py",
            "from sequence_extensions.flow import node\n"
            "CALLS = []\n"
            "@node(auto_resolve=True)\n"
            "def chosen():\n"
            "    CALLS.append('chosen')\n"
            "    return 7\n"
            "@node\n"
            "def other():\n"
            "    CALLS.append('other')\n"
            "    return 8\n",
        )
    )
    document = _v4_document(module, "chosen")

    planned = run_flow(module, document=document, plan_only=True, expand_auto=False)

    assert planned.flow_name == "chosen"
    assert planned.plan["root"]["name"] == "chosen"
    assert module.CALLS == []
    with pytest.raises(ValueError, match="does not match document root 'chosen'"):
        run_flow(module, flow_name="other", document=document, plan_only=True)
    assert module.CALLS == []


def test_fresh_plan_binds_reserved_plan_without_a_seed_document(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "reserved_plan.py",
            "from sequence_extensions.flow import node\n"
            "CALLS = []\n"
            "@node\n"
            "def flow_root(plan, plain, typed: int = 1):\n"
            "    CALLS.append((plan, plain, typed))\n"
            "    return {'plan': plan, 'plain': plain, 'typed': typed}\n",
        )
    )

    planned = run_flow(
        module,
        root_inputs={"plan": 3, "plain": 4, "typed": 5},
        plan_only=True,
        expand_auto=False,
    )

    assert planned.flow_name == "flow_root"
    assert planned.plan["schema"] == "flow-plan/4"
    assert planned.plan["root"]["name"] == "flow_root"
    assert planned.plan["nodes"] == []
    values = {entry["name"]: entry["value"] for entry in planned.plan["parameters"]}
    assert values == {"plan": 3, "plain": 4, "typed": 5}
    assert module.CALLS == []

    executed = run_flow(
        module,
        root_inputs={"plan": 3, "plain": 4, "typed": 5},
        log=tmp_path / "logs",
    )
    assert executed.run.result == {"plan": 3, "plain": 4, "typed": 5}
    assert module.CALLS == [(3, 4, 5)]

    with pytest.raises(ValueError, match="invalid root inputs"):
        run_flow(
            module,
            root_inputs={"plan": 1, "plain": 2, "unknown": 3},
            plan_only=True,
        )


def test_strict_v4_restore_export_round_trip_has_zero_body_calls(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "round_trip.py",
            "from sequence_extensions.flow import node\n"
            "CALLS = {'root': 0, 'leaf': 0}\n"
            "@node\n"
            "def leaf(value, scale=1):\n"
            "    CALLS['leaf'] += 1\n"
            "    return value * scale\n"
            "@node\n"
            "def root(value=2):\n"
            "    CALLS['root'] += 1\n"
            "    return leaf(value)\n",
        )
    )
    document = _v4_document(module, "root", compose=True)
    assert module.CALLS == {"root": 1, "leaf": 0}
    module.CALLS.update(root=0, leaf=0)

    planned = run_flow(module, document=document, plan_only=True, expand_auto=False)

    assert planned.plan == document
    assert module.CALLS == {"root": 0, "leaf": 0}


AUTO_ROOT_FLOW = """\
from sequence_extensions.flow import node
CALLS = []

@node
def leaf():
    CALLS.append('leaf')
    return 1

@node(auto_resolve=True)
def auto_root():
    CALLS.append('root')
    return leaf()
"""


def test_fresh_expand_auto_false_is_strict_even_for_auto_root(tmp_path):
    module = load_flow_module(write_module(tmp_path, "auto_root.py", AUTO_ROOT_FLOW))

    planned = run_flow(module, flow_name="auto_root", plan_only=True, expand_auto=False)

    assert planned.plan["root"]["auto_resolve"] is True
    assert planned.plan["nodes"] == []
    assert planned.plan["returned"] == []
    assert module.CALLS == []


def test_root_auto_overrides_precede_default_planning_expansion(tmp_path):
    module = load_flow_module(write_module(tmp_path, "auto_override.py", AUTO_ROOT_FLOW))
    document = _v4_document(module, "auto_root")
    document["root"]["auto_resolve"] = False

    opened = run_flow(
        module,
        document=document,
        overrides=[
            {
                "nodes": [
                    {
                        "name": "auto_root",
                        "path": ["auto_root"],
                        "instance": 1,
                        "auto_resolve": True,
                    }
                ]
            }
        ],
        plan_only=True,
    )

    assert module.CALLS == ["root"]
    assert opened.plan["root"]["auto_resolve"] is True
    assert [entry["name"] for entry in opened.plan["nodes"]] == ["leaf"]

    module.CALLS.clear()
    document["root"]["auto_resolve"] = True
    closed = run_flow(
        module,
        document=document,
        overrides=[
            {
                "nodes": [
                    {
                        "name": "auto_root",
                        "path": ["auto_root"],
                        "instance": 1,
                        "auto_resolve": False,
                    }
                ]
            }
        ],
        plan_only=True,
    )

    assert module.CALLS == []
    assert closed.plan["root"]["auto_resolve"] is False
    assert closed.plan["nodes"] == []


def test_default_planning_excludes_unmarked_sibling(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "siblings.py",
            "from sequence_extensions.flow import gather, node\n"
            "CALLS = []\n"
            "@node(auto_resolve=True)\n"
            "def marked():\n"
            "    CALLS.append('marked')\n"
            "    return 1\n"
            "@node\n"
            "def unmarked():\n"
            "    CALLS.append('unmarked')\n"
            "    return 2\n"
            "@node\n"
            "def root():\n"
            "    return gather([marked(), unmarked()])\n",
        )
    )
    document = _v4_document(module, "root", compose=True)
    module.CALLS.clear()
    planned = run_flow(module, document=document, plan_only=True)
    assert module.CALLS == [] and planned.plan["nodes"] == []

    document["overrides"].append(
        {"name": "root", "path": ["root"], "instance": 1, "auto_resolve": True}
    )
    planned = run_flow(module, document=document, plan_only=True)
    assert module.CALLS == ["marked"]
    assert [entry["name"] for entry in planned.plan["nodes"]] == ["marked", "unmarked", "gather"]
    assert planned.plan["returned"] == [{"from": 3, "to": 0}]


def test_targeted_resolve_root_then_child_has_pure_enlarged_export_and_no_log(tmp_path):
    module = load_flow_module(write_module(tmp_path, "chosen_v4.py", CHOSEN_FLOW))
    logs = tmp_path / "inspection-logs"

    first = resolve_flow(
        module,
        flow_name="campaign",
        target={"name": "campaign", "path": ["campaign"], "instance": 1},
        executor_options={"log": logs},
    )

    assert first.plan["schema"] == "flow-plan/4"
    assert set(first.plan) == {
        "schema",
        "root",
        "parameters",
        "nodes",
        "edges",
        "returned",
        "overrides",
    }
    assert {(entry["name"], entry["instance"]) for entry in first.nodes} == {
        ("campaign", 1),
        ("leaf", 1),
        ("leaf", 2),
        ("gather", 1),
    }
    assert all(not entry["provisional"] for entry in first.nodes)
    assert all(entry["value"] is None for entry in first.nodes)
    assert all(
        set(entry) == {"name", "path", "instance", "provisional", "value"} for entry in first.nodes
    )
    assert not logs.exists()

    second = resolve_flow(
        module,
        document=first.plan,
        target={"name": "leaf", "path": ["campaign", "leaf"], "instance": 2},
        executor_options={"log": logs},
    )

    by_identity = {(entry["name"], entry["instance"]): entry for entry in second.nodes}
    assert by_identity[("leaf", 1)]["provisional"] is False
    assert by_identity[("leaf", 2)]["provisional"] is True
    assert by_identity[("leaf", 2)]["value"] == 4
    assert second.plan["nodes"]
    assert all("provisional" not in entry for entry in second.plan["nodes"])
    assert not logs.exists()


def test_targeted_resolve_does_not_open_auto_frontier_first(tmp_path):
    module = load_flow_module(write_module(tmp_path, "targeted_auto.py", AUTO_ROOT_FLOW))

    inspection = resolve_flow(
        module,
        flow_name="auto_root",
        target={"name": "auto_root", "path": ["auto_root"], "instance": 1},
    )

    assert module.CALLS == ["root"]
    leaf = next(entry for entry in inspection.nodes if entry["name"] == "leaf")
    assert leaf["provisional"] is False
    assert inspection.plan["returned"] == [{"from": 1, "to": 0}]


def test_untargeted_resolve_drains_effective_auto_cascade_and_includes_root(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "auto_cascade.py",
            "from sequence_extensions.flow import node\n"
            "from sequence_extensions.flow import gather\n"
            "CALLS = []\n"
            "@node(auto_resolve=True)\n"
            "def prepare(case):\n"
            "    CALLS.append(case)\n"
            "    return {'case': case}\n"
            "@node(auto_resolve=True)\n"
            "def expand(limit):\n"
            "    CALLS.append('expand')\n"
            "    return gather([prepare(f'c{i}') for i in range(limit)])\n"
            "@node(auto_resolve=True)\n"
            "def campaign(limit):\n"
            "    CALLS.append('campaign')\n"
            "    return expand(limit)\n",
        )
    )

    inspection = resolve_flow(module, flow_name="campaign", root_inputs={"limit": 2})

    identities = {
        (entry["name"], tuple(entry["path"]), entry["instance"]): entry
        for entry in inspection.nodes
    }
    assert set(identities) == {
        ("campaign", ("campaign",), 1),
        ("expand", ("campaign", "expand"), 1),
        ("prepare", ("campaign", "expand", "prepare"), 1),
        ("prepare", ("campaign", "expand", "prepare"), 2),
        ("gather", ("campaign", "expand", "gather"), 1),
    }
    assert identities[("campaign", ("campaign",), 1)]["provisional"] is False
    assert identities[("expand", ("campaign", "expand"), 1)]["provisional"] is False
    assert identities[("prepare", ("campaign", "expand", "prepare"), 1)]["provisional"] is True
    assert module.CALLS.count("campaign") == 1
    assert module.CALLS.count("expand") == 1
    assert module.CALLS.count("c0") == 1
    assert module.CALLS.count("c1") == 1


def test_execute_restored_plan_recomposes_all_bodies_and_writes_complete_log(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "fresh_execute.py",
            "from sequence_extensions.flow import node\n"
            "CALLS = []\n"
            "@node(auto_resolve=True)\n"
            "def leaf(value, scale=1):\n"
            "    CALLS.append('leaf')\n"
            "    return value * scale\n"
            "@node(auto_resolve=True)\n"
            "def root(value=2):\n"
            "    CALLS.append('root')\n"
            "    return leaf(value)\n",
        )
    )
    inspection = resolve_flow(module, flow_name="root", root_inputs={"value": 5})
    assert module.CALLS == ["root", "leaf"]
    module.CALLS.clear()
    logs = tmp_path / "run-logs"

    executed = run_flow(
        module,
        document=inspection.plan,
        overrides=[
            {
                "nodes": [
                    {
                        "name": "leaf",
                        "path": ["root", "leaf"],
                        "instance": 1,
                        "params": [{"name": "scale", "value": 3}],
                    }
                ]
            }
        ],
        log=logs,
    )

    assert executed.run.status == "ok"
    assert executed.run.result == 15
    assert module.CALLS == ["root", "leaf"]
    records = RunLog.records(executed.run.log)
    node_records = [record for record in records if record["record"] == "node"]
    assert {record["node"] for record in node_records} == {"root", "leaf"}
    assert all(record["status"] == "ok" for record in node_records)
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "ok"
    original_leaf = next(entry for entry in inspection.plan["nodes"] if entry["name"] == "leaf")
    original_scale = next(entry for entry in original_leaf["params"] if entry["name"] == "scale")
    assert original_scale["value"] == 1


def test_execute_returns_actual_post_recomposition_structure(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "post_execute_plan.py",
            "from sequence_extensions.flow import node\n"
            "@node\n"
            "def leaf(value):\n"
            "    return value * 2\n"
            "@node\n"
            "def root(value=2):\n"
            "    return leaf(value)\n",
        )
    )
    document = _v4_document(module, "root")

    executed = run_flow(module, document=document, log=tmp_path / "logs")

    assert executed.run.result == 4
    assert [entry["name"] for entry in executed.plan["nodes"]] == ["leaf"]
    assert executed.plan["returned"] == [{"from": 1, "to": 0}]


def test_execute_applies_root_and_pruned_descendant_overrides(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "ancestor_overrides.py",
            "from sequence_extensions.flow import node\n"
            "@node\n"
            "def leaf(value, scale=1):\n"
            "    return value * scale\n"
            "@node\n"
            "def root(value=2):\n"
            "    return leaf(value)\n",
        )
    )
    document = _v4_document(module, "root", compose=True)

    executed = run_flow(
        module,
        document=document,
        overrides=[
            {"parameters": [{"name": "value", "value": 5}]},
            {
                "nodes": [
                    {
                        "name": "leaf",
                        "path": ["root", "leaf"],
                        "instance": 1,
                        "params": [{"name": "scale", "value": 3}],
                    }
                ]
            },
        ],
        log=tmp_path / "logs",
    )

    assert executed.run.result == 15
    leaf = next(entry for entry in executed.plan["nodes"] if entry["name"] == "leaf")
    scale = next(param for param in leaf["params"] if param["name"] == "scale")
    assert scale["value"] == 3


def test_failed_execute_attaches_actual_partial_structure_and_preserves_log(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "failed_execute_plan.py",
            "from sequence_extensions.flow import node\n"
            "@node\n"
            "def leaf():\n"
            "    raise ValueError('leaf failed')\n"
            "@node\n"
            "def root():\n"
            "    return leaf()\n",
        )
    )
    document = _v4_document(module, "root")
    logs = tmp_path / "logs"

    with pytest.raises(ValueError, match="leaf failed") as excinfo:
        run_flow(module, document=document, log=logs)

    error = excinfo.value
    assert type(error) is ValueError
    assert [entry["name"] for entry in error.plan["nodes"]] == ["leaf"]
    assert error.plan["returned"] == [{"from": 1, "to": 0}]
    records = RunLog.records(error.run.log)
    assert {record.get("node") for record in records if record["record"] == "node"} == {
        "root",
        "leaf",
    }
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "error"


def test_targeted_composite_replays_in_selected_module_and_pends_leaf(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "selected_module_composite.py",
            "from sequence_extensions.flow import node\n"
            "CALLS = []\n"
            "@node\n"
            "def leaf(value=1, scale=1):\n"
            "    CALLS.append(('leaf', value, scale))\n"
            "    return value * scale\n"
            "@node\n"
            "def branch(value):\n"
            "    CALLS.append(('branch', value))\n"
            "    return leaf(value)\n"
            "@node\n"
            "def root(value=2):\n"
            "    CALLS.append(('root', value))\n"
            "    return branch(value)\n",
        )
    )
    with FlowExecutor(log=None) as flow:
        graph = flow.construct(flow.lazy_root(module.root, 4), expand=False)
        flow.resolve(graph, graph._root)
        flow.resolve(graph, graph.find("branch"))
        document = flow.export_plan(graph)
    module.CALLS.clear()

    with FlowExecutor(log=None) as flow:
        displayed = flow.construct(flow.lazy_root(module.root, plan=document), plan=document)
        assert flow.export_plan(displayed) == document
    assert module.CALLS == []

    composite = resolve_flow(
        tmp_path / "selected_module_composite.py",
        flow_name="root",
        document=document,
        target={"name": "branch", "path": ["root", "branch"], "instance": 1},
    )
    assert module.CALLS == [("root", 4), ("branch", 4)]
    assert {(entry["name"], entry["provisional"]) for entry in composite.nodes} == {
        ("root", False),
        ("branch", False),
        ("leaf", False),
    }

    module.CALLS.clear()
    leaf = resolve_flow(
        tmp_path / "selected_module_composite.py",
        flow_name="root",
        document=composite.plan,
        target={"name": "leaf", "path": ["root", "branch", "leaf"], "instance": 1},
    )
    assert module.CALLS == [("root", 4), ("branch", 4), ("leaf", 4, 1)]
    assert next(entry for entry in leaf.nodes if entry["name"] == "leaf")["value"] == 4


def test_execute_rejects_unconsumed_override_with_complete_error_log(tmp_path):
    module = load_flow_module(
        write_module(
            tmp_path,
            "unconsumed_override.py",
            "from sequence_extensions.flow import gather, node\n"
            "@node\n"
            "def root():\n"
            "    return gather([])\n",
        )
    )
    document = _v4_document(module, "root")
    document["overrides"].append(
        {
            "name": "leaf",
            "path": ["root", "leaf"],
            "instance": 1,
            "params": [{"name": "value", "value": 4}],
        }
    )

    with pytest.raises(PlanError, match=r"leaf.*root.*leaf.*1") as excinfo:
        run_flow(module, document=document, log=tmp_path / "logs")

    error = excinfo.value
    assert error.run.status == "error"
    assert error.plan["overrides"][0]["name"] == "leaf"
    records = RunLog.records(error.run.log)
    assert records[0]["record"] == "run_start"
    assert records[-1]["record"] == "run_end"
    assert records[-1]["status"] == "error"
    assert "unconsumed override" in records[-1]["error"]["message"]
    assert {record.get("node") for record in records if record["record"] == "node"} == {"root"}


def test_old_plan_schema_is_rejected_before_selection_or_execution(tmp_path):
    module = load_flow_module("runner.flows")
    old = _v4_document(module, "double", {"values": [1, 2]})
    old["schema"] = "flow-plan/3"
    with pytest.raises(ValueError, match="unsupported plan schema 'flow-plan/3'"):
        run_flow(module, document=old, plan_only=True)
