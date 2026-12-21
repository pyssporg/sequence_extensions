"""Headless run API: module loading, selection, the gate, and the run unit."""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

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
    document = {
        "schema": "flow-plan/3",
        "parameters": [],
        "nodes": [],
        "edges": [],
    }

    assert require_plan_document(document) is document


def test_require_plan_document_rejects_another_schema():
    with pytest.raises(ValueError, match="expected schema 'flow-plan/3', got 'flow-plan/2'"):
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
    assert headless.plan["schema"] == "flow-plan/3"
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
    assert projected["plan"]["schema"] == "flow-plan/3"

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
    with pytest.raises(ValueError, match="unknown root input"):
        run_flow(
            module,
            flow_name="flow_root",
            root_inputs={"plan": 1, "plain": 2, "tag": "x"},
            plan_only=True,
        )


def test_root_inputs_with_plan_parameter_map_var_keyword_extras(tmp_path):
    module = write_module(
        tmp_path,
        "root_inputs.py",
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def flow_root(plan, **extra):\n"
        "    return {'plan': plan, 'extra': extra}\n",
    )
    headless = run_flow(
        module,
        flow_name="flow_root",
        root_inputs={"plan": 1, "tag": "x"},
        log=tmp_path / "logs",
    )
    assert headless.run.result == {"plan": 1, "extra": {"tag": "x"}}


def test_root_inputs_document_records_var_keyword_extras(tmp_path):
    module = write_module(
        tmp_path,
        "root_inputs.py",
        "from sequence_extensions.flow import node\n"
        "@node\n"
        "def flow_root(plan, **extra):\n"
        "    return plan\n",
    )
    _, fn = select_flow(load_flow_module(module), "flow_root")
    doc = headless_api.root_inputs_document(fn, {"plan": 1, "tag": "x"})
    tag = next(entry for entry in doc["parameters"] if entry["name"] == "tag")
    assert tag == {
        "name": "tag",
        "type": "",
        "required": False,
        "default": None,
        "value": "x",
    }


def test_node_override_by_path_instance_and_by_name():
    fresh = run_flow(
        "runner.flows",
        flow_name="double",
        root_inputs={"values": [1, 2]},
        plan_only=True,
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
    ).plan
    target = next(n for n in edited["nodes"] if n["name"] == "bump" and n["instance"] == 2)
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
    fresh = run_flow(
        "runner.flows",
        flow_name="double",
        root_inputs={"values": [1, 2]},
        plan_only=True,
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
    ).plan
    targets = {
        node["instance"]: node["auto_resolve"]
        for node in edited["nodes"]
        if node["name"] == "bump"
    }
    assert targets == {1: True, 2: False}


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
            "auto_resolve must be true or false",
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
from sequence_extensions.futures import unpack

@node(auto_resolve=True)
def prepare(case):
    return {"case": case}

@node(auto_resolve=True)
def expand(limit):
    return unpack([prepare.submit(f"c{i}") for i in range(limit)])

@node
def campaign(limit):
    return expand.submit(limit)
"""

CHOSEN_FLOW = """\
from sequence_extensions.flow import node
from sequence_extensions.futures import unpack

@node
def leaf(value):
    return value * 2

@node
def campaign():
    return unpack([leaf.submit(1), leaf.submit(2)])
"""

DESCENDANT_FLOW = """\
from sequence_extensions.flow import node
from sequence_extensions.futures import unpack

@node
def leaf(value, factor=1):
    return value * factor

@node
def expand():
    return unpack([leaf.submit(1), leaf.submit(2)])

@node
def campaign():
    return expand.submit()
"""


# ---------------------------------------------------------------- #
# resolve_flow: frontier, chosen occurrence, descendants, validation
# ---------------------------------------------------------------- #
def test_resolve_flow_resolves_auto_resolve_frontier_with_snapshots(tmp_path):
    module = write_module(tmp_path, "auto_flow.py", AUTO_FLOW)

    inspection = resolve_flow(
        module, flow_name="campaign", root_inputs={"limit": 2}
    )

    assert isinstance(inspection, HeadlessInspection)
    assert dataclasses.is_dataclass(inspection)
    with pytest.raises(dataclasses.FrozenInstanceError):
        inspection.flow_name = "other"
    assert inspection.flow_name == "campaign"
    assert inspection.plan["schema"] == "flow-plan/3"
    by_identity = {(node["name"], node["instance"]): node for node in inspection.nodes}
    assert set(by_identity) == {("expand", 1), ("prepare", 1), ("prepare", 2)}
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

    inspection = resolve_flow(
        module,
        flow_name="campaign",
        target={"name": "leaf", "path": ["campaign", "leaf"], "instance": 2},
    )

    by_identity = {(node["name"], node["instance"]): node for node in inspection.nodes}
    assert set(by_identity) == {("leaf", 1), ("leaf", 2)}
    assert by_identity[("leaf", 1)]["provisional"] is False
    assert by_identity[("leaf", 1)]["value"] is None
    assert by_identity[("leaf", 2)]["provisional"] is True
    assert by_identity[("leaf", 2)]["value"] == 4
    assert by_identity[("leaf", 2)]["path"] == ["campaign", "leaf"]


def test_resolve_flow_reconstructs_ancestor_and_applies_descendant_override(tmp_path):
    module = write_module(tmp_path, "descendant_flow.py", DESCENDANT_FLOW)
    leaf_path = ["campaign", "expand", "leaf"]

    first = resolve_flow(
        module,
        flow_name="campaign",
        target={"name": "expand", "path": ["campaign", "expand"], "instance": 1},
    )
    assert ("leaf", 1) in {(node["name"], node["instance"]) for node in first.nodes}

    second = resolve_flow(
        module,
        flow_name="campaign",
        document=first.plan,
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

    by_identity = {(node["name"], node["instance"]): node for node in second.nodes}
    assert by_identity[("leaf", 1)]["provisional"] is True
    assert by_identity[("leaf", 1)]["value"] == 10
    assert by_identity[("leaf", 2)]["provisional"] is False
    assert by_identity[("leaf", 2)]["value"] is None
    plan_leaf = next(
        entry
        for entry in second.plan["nodes"]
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
