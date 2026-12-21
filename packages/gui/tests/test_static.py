"""Contract tests for the offline static frontend."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
STATIC = REPO_ROOT / "packages" / "gui" / "src" / "seq_ext_gui" / "static"
STATIC_FILES = ["index.html", "styles.css", "app.js", "plan.js", "run.js", "graph.js"]
SAMPLE_PLAN = REPO_ROOT / "packages" / "gui" / "examples" / "imaginary_flow" / "plan.json"


def read(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


def function_body(source: str, name: str) -> str:
    match = re.search(rf"function {name}\([^)]*\) \{{(.*?)\n\}}", source, re.DOTALL)
    assert match, f"{name} helper not found"
    return match.group(1)


@pytest.mark.parametrize("name", STATIC_FILES)
def test_static_file_exists_and_is_not_empty(name: str) -> None:
    path = STATIC / name
    assert path.is_file(), f"missing packages/gui/src/seq_ext_gui/static/{name}"
    assert path.stat().st_size > 0, f"empty static asset: {name}"


def test_index_html_is_fully_local() -> None:
    html = read("index.html")
    assert not re.search(r"https?://", html, re.IGNORECASE), "external URL in index.html"
    assert "//cdn" not in html.lower(), "CDN reference in index.html"
    assert not re.search(r"\bcdn\.", html, re.IGNORECASE), "CDN host in index.html"

    refs = re.findall(r"""(?:src|href)\s*=\s*["']([^"']+)["']""", html)
    assert refs, "index.html should reference its static assets"
    for ref in refs:
        assert ref.startswith("/static/"), f"non-local asset reference: {ref}"


def test_no_innerhtml_assignment() -> None:
    # Engine text is untrusted: the UI must build nodes with textContent only.
    for name in ("app.js", "graph.js"):
        source = read(name)
        assert not re.search(r"\.innerHTML\s*=", source), f"innerHTML assignment in {name}"
        assert not re.search(r"\.outerHTML\s*=", source), f"outerHTML assignment in {name}"


def test_app_js_references_http_api() -> None:
    source = read("app.js")
    for endpoint in (
        "/api/evaluate",
        "/api/resolve",
        "/api/execute",
        "/api/jobs/",
        "/api/file?path=",
    ):
        assert endpoint in source, f"app.js does not call {endpoint}"


@pytest.mark.parametrize("name", ["app.js", "plan.js", "run.js", "graph.js"])
def test_javascript_parses_as_an_es_module(name: str) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    proc = subprocess.run(
        [node, "--check", str(STATIC / name)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"node --check failed for {name}:\n{proc.stderr}"


def test_app_js_dom_ids_exist_in_html() -> None:
    html = read("index.html")
    source = read("app.js")
    defined = set(re.findall(r"""\bid\s*=\s*["']([^"']+)["']""", html))
    referenced = set(re.findall(r"""\$\(\s*["']([^"']+)["']\s*\)""", source))
    referenced |= set(re.findall(r"""getElementById\(\s*["']([^"']+)["']\s*\)""", source))
    missing = sorted(referenced - defined)
    assert not missing, f"app.js references missing DOM ids: {missing}"


def test_no_inline_event_handlers_or_external_assets() -> None:
    html = read("index.html")
    assert not re.search(r"<[^>]+\son[a-z]+\s*=", html, re.IGNORECASE), "inline handler"
    for name in ("app.js", "graph.js"):
        source = read(name)
        urls = re.findall(r"https?://[^\s\"'`]+", source)
        external = [url for url in urls if not url.startswith("http://www.w3.org/")]
        assert not external, f"external URL in {name}: {external}"


def test_module_script_runs_after_dom() -> None:
    html = read("index.html")
    assert '<script type="module" src="/static/app.js"></script>' in html
    assert html.rindex("/static/app.js") > html.rindex("</main>")


def test_plan_module_pure_helpers(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    plan_uri = (STATIC / "plan.js").as_uri()
    source = read("plan.js")
    for field in ("schema", "parameters", "nodes", "edges"):
        assert field in source, f"plan.js omits {field}"
    assert "flow-plan/3" in source
    assert "auto_resolve" in source
    assert "read_only" in source and "reason" in source
    assert "provisional" not in source and "resolved_value" not in source

    script = tmp_path / "plan_module.mjs"
    script.write_text(
        f"""
import {{
  buildRootPlan,
  clonePlan,
  indexResolved,
  nodeKey,
  normalizePlan,
  paramDisplay,
  planDocument,
}} from {plan_uri!r};

function check(value, message) {{
  if (!value) throw new Error(message);
}}

const node = {{ id: 1, name: "simulate", path: ["pipeline", "simulate"], instance: 2 }};
check(nodeKey(node) !== nodeKey({{ ...node, instance: 3 }}), "nodeKey ignores instance");
check(nodeKey(node) !== nodeKey({{ ...node, path: ["x", "simulate"] }}), "nodeKey ignores path");

const raw = {{
  parameters: [{{ name: "n", value: 2 }}],
  nodes: [{{ id: 1, name: "simulate", params: [{{ name: "gain", value: 0.8 }}] }}],
  edges: [{{ source: 1, target: 2, param: "x" }}],
}};
const normalized = normalizePlan(raw);
check(normalized !== raw && raw.nodes[0].kind === undefined, "normalizePlan mutates input");
check(normalized.nodes[0].kind === "node", "kind default");
check(normalized.nodes[0].auto_resolve === false, "auto_resolve default");
check(normalized.nodes[0].path.length === 0, "path default");
check(normalized.edges[0].from === 1 && normalized.edges[0].to === 2, "edge alias lost");
check(!("editable" in normalized.parameters[0]), "display field added to plan");
check(!("provisional" in normalized.nodes[0]), "provisional added to plan");

const doc = planDocument(normalized);
check(doc !== normalized, "planDocument must copy");
doc.nodes[0].name = "changed";
check(normalized.nodes[0].name === "simulate", "planDocument copy shares nodes");

check(
  paramDisplay({{ read_only: true, reason: "bound" }}).editable === false &&
    paramDisplay({{ read_only: true, reason: "bound" }}).note === "bound",
  "read_only display lost",
);
check(paramDisplay({{}}).editable === true && paramDisplay({{}}).note === null, "editable display");

const root = buildRootPlan({{
  params: [{{ name: "n", type: "int", required: false, default: 2 }}],
}});
check(root.parameters[0].name === "n" && root.parameters[0].value === 2, "root parameter");
check(root.nodes.length === 0 && root.edges.length === 0, "root plan has child nodes");

const map = indexResolved([
  {{ name: "simulate", path: ["pipeline", "simulate"], instance: 2, provisional: true, value: 3 }},
]);
check(map.size === 1 && map.get(nodeKey(node)).value === 3, "resolved snapshot key");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"plan module test failed:\n{proc.stderr}"


def test_build_payload_shape() -> None:
    body = function_body(read("app.js"), "buildPayload")
    for key in ("flow_file", "flow_name", "plan"):
        assert re.search(rf"\b{key}\b", body), f"buildPayload omits {key}"
    for removed in ("config_file", "config_text", "cwd", "overrides"):
        assert not re.search(rf"\b{removed}\b", body), f"buildPayload still sends {removed}"
    assert "planDocument(state.plan)" in body
    assert re.search(r"state\.plan\s*\?", body), "plan should be null when absent"


def test_execute_payload_and_endpoints() -> None:
    source = read("app.js")
    assert "new EventSource(" in source
    assert "/api/jobs/" in source and "/events" in source and "/cancel" in source
    assert "/api/tree?path=" in source
    assert 'method: "PUT"' not in source
    assert "content: state.configText" not in source


def test_plan_import_recovers_the_flow_root(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = read("app.js")
    body = function_body(source, "planFlowName")

    import_body = function_body(source, "importPlanText")
    assert "await inventoryReady" in import_body, "import must wait for discovery"
    assert "planFlowName(document)" in import_body, "import must recover the plan root"
    assert import_body.index("planFlowName(document)") < import_body.index("applyPlan(document"), (
        "the root must be known before the plan is applied"
    )

    script = tmp_path / "plan_root.mjs"
    script.write_text(
        "const state = { nodes: [], flowName: null };\n"
        "function planFlowName(plan) {\n"
        + body
        + "\n}\n"
        + """
function check(actual, expected, message) {
  if (actual !== expected) throw new Error(`${message}: ${actual}`);
}
const plan = {
  nodes: [
    { name: "prepare_data", path: ["pipeline", "prepare_data"] },
    { name: "simulate", path: ["pipeline", "simulate"] },
  ],
};
state.nodes = [{ name: "pipeline" }, { name: "prepare_data" }, { name: "simulate" }];
check(planFlowName(plan), "pipeline", "root recovered from unused flow names");
state.nodes = [{ name: "simulate" }, { name: "postprocess" }];
check(planFlowName(plan), null, "foreign plan node rejected");
state.nodes = [{ name: "pipeline" }];
check(
  planFlowName({
    nodes: [
      { name: "pipeline", path: ["a", "x"] },
      { name: "pipeline", path: ["b", "y"] },
    ],
  }),
  null,
  "ambiguous roots rejected",
);
state.nodes = [{ name: "pipeline" }, { name: "other" }];
check(planFlowName({ nodes: [] }), null, "rootless plan stays ambiguous");

state.nodes = [
  { name: "campaign" },
  { name: "evaluate" },
  { name: "simulate" },
  { name: "summarize" },
];
const gather_plan = {
  nodes: [
    { name: "simulate", path: ["campaign", "simulate"] },
    { name: "evaluate", path: ["campaign", "evaluate"] },
    { name: "gather", kind: "gather", path: ["gather"] },
    { name: "summarize", path: ["campaign", "summarize"] },
  ],
};
check(planFlowName(gather_plan), "campaign", "engine gather node is not a root");
state.nodes = [
  { name: "campaign" },
  { name: "report" },
  { name: "evaluate" },
  { name: "simulate" },
  { name: "summarize" },
];
check(planFlowName(gather_plan), "campaign", "path fallback when two flows are unused");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"plan root recovery test failed:\n{proc.stderr}"


def test_resolve_ui_controls_and_target_identity(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    html = read("index.html")
    source = read("app.js")

    assert 'id="resolve-node"' in html
    assert 'id="resolve-node" class="small" disabled' in html
    assert "Resolve node" in html
    assert 'resolveNode: $("resolve-node")' in source
    assert "state.resolving = false" in source
    assert "function selectedPlanNode" in source
    assert "function syncResolveButton" in source
    assert "function resolveNodeByKey" in source
    assert "function resolveSelectedNode" in source
    assert "function handleResolveResult" in source
    assert "onResolve: resolveNodeByKey" in source
    assert 'ui.resolveNode.addEventListener("click", resolveSelectedNode)' in source
    graph_source = read("graph.js")
    assert 'group.addEventListener("dblclick"' in graph_source
    assert "options.onResolve(key)" in graph_source
    assert "function buildAutoResolveToggle" in source
    toggle = function_body(source, "buildAutoResolveToggle")
    assert 'input.type = "checkbox"' in toggle
    assert "input.checked = node.auto_resolve === true" in toggle
    assert "node.auto_resolve = input.checked" in toggle
    resolve_key = function_body(source, "resolveNodeByKey")
    assert "selectNode(key)" in resolve_key
    assert "resolveSelectedNode()" in resolve_key
    resolve = function_body(source, "resolveSelectedNode")
    assert '"/api/resolve"' in resolve
    assert re.search(r"\bname:\s*node\.name\b", resolve)
    assert re.search(r"\bpath:\s*Array\.isArray\(node\.path\)", resolve)
    assert re.search(r"\binstance:\s*node\.instance\s*\?\?\s*1", resolve)
    assert "syncControls()" in function_body(source, "clearPlan")
    assert "clearPlan()" in function_body(source, "resetForRoot")
    assert "syncResolveButton()" in function_body(source, "renderNodeEditor")
    assert "syncControls()" in function_body(source, "renderCurrentPlan")

    plan_uri = (STATIC / "plan.js").as_uri()
    script = tmp_path / "resolve_target.mjs"
    script.write_text(
        f"import {{ nodeKey }} from {plan_uri!r};\n"
        "const ROOT_NODE_ID = 'root';\n"
        "const node = {\n"
        "  id: 7,\n"
        "  name: 'simulate',\n"
        "  path: ['pipeline', 'simulate'],\n"
        "  instance: 2,\n"
        "  params: [],\n"
        "};\n"
        "const state = {\n"
        "  flowFile: 'flows.py',\n"
        "  flowName: 'pipeline',\n"
        "  plan: { nodes: [node] },\n"
        "  draft: false,\n"
        "  planning: false,\n"
        "  selectedKey: nodeKey(node),\n"
        "  resolving: false,\n"
        "  nodes: [],\n"
        "};\n"
        "let posted = null;\n"
        "let received = null;\n"
        "function flowSelectionError() { return null; }\n"
        "function hideEvalError() {}\n"
        "function showEvalError(text) { throw new Error(text); }\n"
        "function buildPayload() {\n"
        "  return {\n"
        "    flow_file: state.flowFile,\n"
        "    flow_name: state.flowName,\n"
        "    plan: { checked: true },\n"
        "  };\n"
        "}\n"
        "function postJson(path, payload) {\n"
        "  posted = { path, payload };\n"
        "  return Promise.resolve({ ok: true });\n"
        "}\n"
        "function handleResolveResult(result) { received = result; }\n"
        "function syncControls() {}\n"
        "function renderCurrentPlan() {}\n"
        "function selectedPlanNode() {\n"
        + function_body(source, "selectedPlanNode")
        + "\n}\n"
        "async function resolveSelectedNode() {\n"
        + function_body(source, "resolveSelectedNode")
        + "\n}\n"
        + """
function check(value, message) {
  if (!value) throw new Error(message);
}
await resolveSelectedNode();
check(posted && posted.path === "/api/resolve", "resolve endpoint not called");
check(posted.payload.flow_file === "flows.py", "flow file missing");
check(posted.payload.plan.checked === true, "plan payload missing");
check(posted.payload.target.name === "simulate", "target name missing");
check(
  Array.isArray(posted.payload.target.path) &&
    posted.payload.target.path.join("/") === "pipeline/simulate",
  "target path missing",
);
check(posted.payload.target.instance === 2, "target instance missing");
check(state.resolving === false, "busy state not cleared");
check(received && received.ok === true, "resolve result not handled");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"resolve target identity test failed:\n{proc.stderr}"


def test_resolve_merges_snapshots_and_preserves_selection(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = read("app.js")
    plan_uri = (STATIC / "plan.js").as_uri()
    script = tmp_path / "resolve_merge.mjs"
    script.write_text(
        f"import {{ indexResolved, nodeKey }} from {plan_uri!r};\n"
        "const ROOT_NODE_ID = 'root';\n"
        "const selected = {\n"
        "  id: 2, name: 'simulate', path: ['inspect_pipeline', 'simulate'], instance: 1,\n"
        "};\n"
        "const state = {\n"
        "  flowName: 'pipeline',\n"
        "  nodes: [],\n"
        "  plan: { nodes: [selected] },\n"
        "  inspection: new Map(),\n"
        "  selectedKey: nodeKey(selected),\n"
        "};\n"
        "let applied = null;\n"
        "let warnings = null;\n"
        "function showEvalError(text) { throw new Error(text); }\n"
        "function renderWarnings(list) { warnings = list; }\n"
        "function hideEvalError() {}\n"
        "function syncNodeSelection() {}\n"
        "function applyPlan(plan, options) { applied = { plan, options }; }\n"
        "function handleResolveResult(result) {\n"
        + function_body(source, "handleResolveResult")
        + "\n}\n"
        + """
function check(value, message) {
  if (!value) throw new Error(message);
}
const result = {
  ok: true,
  flow_name: "pipeline",
  warnings: ["warn"],
  plan: {
    nodes: [
      {
        id: 1,
        name: "expand_branches",
        path: ["inspect_pipeline", "expand_branches"],
        instance: 1,
      },
      { id: 2, name: "simulate", path: ["inspect_pipeline", "simulate"], instance: 1 },
      { id: 3, name: "simulate", path: ["inspect_pipeline", "simulate"], instance: 2 },
    ],
  },
  resolved: [
    {
      name: "simulate",
      path: ["inspect_pipeline", "simulate"],
      instance: 1,
      provisional: true,
      value: "a.json",
    },
    {
      name: "simulate",
      path: ["inspect_pipeline", "simulate"],
      instance: 2,
      provisional: false,
      value: null,
    },
  ],
};
handleResolveResult(result);
check(warnings && warnings[0] === "warn", "warnings not rendered");
check(applied && applied.options.selectedKey === state.selectedKey, "selection key not preserved");
check(applied.options.status.includes("resolved"), "resolved status missing");
check(state.inspection.size === 2, "resolved snapshots not indexed separately");
check(
  state.inspection.get(nodeKey(selected)).value === "a.json",
  "resolved snapshot missing from inspection map",
);
check(
  !("provisional" in result.plan.nodes[1]) && !("resolved_value" in result.plan.nodes[1]),
  "provisional data merged into plan nodes",
);
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"resolve merge test failed:\n{proc.stderr}"


def test_execute_requires_a_selected_flow(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = read("app.js")
    assert "flowSelectionError()" in function_body(source, "evaluate")
    assert "flowSelectionError()" in function_body(source, "execute"), (
        "execute must refuse a run without a flow instead of failing in the worker"
    )

    script = tmp_path / "flow_guard.mjs"
    script.write_text(
        "const state = { nodes: [], flowName: null };\n"
        "function flowSelectionError() {\n"
        + function_body(source, "flowSelectionError")
        + "\n}\n"
        + """
function check(actual, expected, message) {
  if (actual !== expected) throw new Error(`${message}: ${actual}`);
}
check(flowSelectionError() !== null, true, "no flow is rejected");
state.nodes = [{ name: "a" }, { name: "b" }];
check(flowSelectionError(), "Select a flow node first (2 available).", "count is reported");
state.flowName = "a";
check(flowSelectionError(), null, "selected flow passes");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"flow selection guard test failed:\n{proc.stderr}"


def test_plan_import_export_controls() -> None:
    html = read("index.html")
    source = read("app.js")
    toolbar = html[html.index('id="import-plan"') : html.index('id="cancel"')]
    for element_id in ("import-plan", "export-plan", "plan-file", "plan-status"):
        assert f'id="{element_id}"' in toolbar, f"#{element_id} must sit in the graph toolbar"
    assert 'accept=".json,application/json"' in html
    assert 'type="file"' in html
    assert 'id="dirty-hint"' not in html
    assert 'id="evaluate"' not in html

    assert 'id="flow-file"' not in html
    assert "Flow file" not in html
    assert "<h2>Plan</h2>" not in html
    assert "plan-actions" not in html

    assert "function importPlanText" in source
    assert "document.schema !== SCHEMA_MARKER" in source
    assert "flow-plan/3" in source
    assert "function exportPlan" in source
    assert "JSON.stringify(planDocument(state.plan), null, 2)" in source
    assert '"plan.json"' in source
    assert "ui.importPlan.addEventListener" in source
    assert "ui.exportPlan.addEventListener" in source


def test_project_root_switch_controls() -> None:
    html = read("index.html")
    source = read("app.js")

    for element_id in ("project-root", "open-root", "root-status"):
        assert f'id="{element_id}"' in html, f"missing project root control #{element_id}"
    assert 'aria-label="Project root path"' in html
    assert re.search(
        r'<div id="root-status"[^>]*\brole="status"[^>]*\baria-live="polite"',
        html,
    ), "root status must be a polite live region"
    assert html.index('id="project-root"') < html.index('id="file-list"'), (
        "project root controls must sit above the file browser"
    )

    assert "/api/root" in source, "app.js does not call /api/root"
    assert 'putJson("/api/root", { path })' in source, "root switch must use PUT"
    assert "function switchRoot" in source
    assert 'ui.openRoot.addEventListener("click", switchRoot)' in source
    assert 'ui.projectRoot.addEventListener("keydown"' in source, "Enter wiring is missing"
    assert "health.project_root" in source

    for text in (html, source):
        assert not re.search(r"https?://", text, re.IGNORECASE), "external URL introduced"


def test_file_browser_routes_py_and_json() -> None:
    source = read("app.js")
    assert 'lower.endsWith(".py")' in source, "clicking .py must select the workflow"
    assert 'lower.endsWith(".json")' in source, "clicking .json must import a plan"
    assert "await importPlanText(" in source


def test_file_browser_is_a_lazy_tree() -> None:
    html = read("index.html")
    source = read("app.js")
    css = read("styles.css")

    assert 'id="file-list"' in html, "missing tree control #file-list"
    assert 'id="refresh-tree"' not in html, "tree refresh is merged into #open-root"
    assert "function syncRootButton" in source
    assert '"Refresh"' in source and '"Open"' in source
    assert 'id="crumbs"' not in html, "breadcrumb nav must be gone"
    assert "crumbs" not in source, "breadcrumb renderer must be gone"
    assert re.search(r'id="file-list"[^>]*role="tree"', html), "#file-list must be a tree"

    assert re.search(r'setAttribute\("role", "treeitem"\)', source)
    assert re.search(r"setAttribute\(\"aria-expanded\"", source)
    assert re.search(r"setAttribute\(\"aria-level\"", source)
    assert "state.expanded" in source
    assert "children: new Map()" in source
    assert "function fetchDir" in source
    assert "function toggleDir" in source
    assert "function renderTree" in source
    assert "function refreshTree" in source
    assert "function appendEntries" in source
    assert "loadTree(" not in source, "the flat loader must be replaced"
    assert "No .py or .json files here." in source

    toggle = function_body(source, "toggleDir")
    assert "state.expanded.has(path)" in toggle
    assert "fetchDir(" in toggle
    assert "renderTree()" in toggle

    refresh = function_body(source, "refreshTree")
    assert "state.expanded" in refresh, "refresh must keep the expanded set"
    assert "Promise.all" in refresh
    assert "renderTree()" in refresh

    click = source[source.index('ui.fileList.addEventListener("click"') :]
    assert "toggleDir(path)" in click
    assert "loadTree(" not in click

    assert re.search(r"\.file-list\s*\{[^}]*max-height:\s*320px", css, re.DOTALL)
    assert ".crumbs" not in css


def test_node_inventory_discovery() -> None:
    html = read("index.html")
    source = read("app.js")

    assert 'id="node-inventory"' in html
    assert 'class="node-inventory"' in html
    assert 'aria-label="Node inventory"' in html
    assert 'role="listbox"' in html

    assert "/api/discover" in source
    assert "function loadNodeInventory" in source
    assert "function renderNodeCards" in source
    assert "data-node-name" in source
    assert 'postJson("/api/discover", { flow_file: path })' in source
    assert "function selectFlow" in source
    assert "Select a .py file to list nodes." in source
    assert "Loading nodes…" in source
    assert "No nodes found." in source
    assert 'card.className = "node-card"' in source
    assert 'label.textContent = "preview"' in source


def test_auto_plan_root_and_required_inputs() -> None:
    html = read("index.html")
    source = read("app.js")
    plan_source = read("plan.js")

    assert 'id="evaluate"' not in html
    assert 'id="flow-select"' not in html
    for removed in ("flow-params", "flow-params-status", "flow-params-error"):
        assert f'id="{removed}"' not in html
    assert "buildRootPreview" not in source
    assert "applyPreviewPlan" not in source
    assert "state.preview" not in source
    assert "function buildRootPlan" in plan_source
    assert "function validateRequiredInputs" in source
    assert "Missing required flow parameter(s): " in source
    assert "Fill required inputs, then Evaluate." not in source
    assert "function scheduleEvaluate" in source
    assert "planToken" in source
    assert "planning…" in source
    select_flow = function_body(source, "selectFlow")
    assert "applyPlan(buildRootPlan(card)" in select_flow
    assert "await evaluate()" in select_flow
    evaluate_body = function_body(source, "evaluate")
    assert 'postJson("/api/evaluate"' in evaluate_body
    assert "if (token !== planToken) return" in evaluate_body
    schedule = function_body(source, "scheduleEvaluate")
    assert "setTimeout" in schedule and "evaluate()" in schedule


def test_plan_has_no_run_options_surface() -> None:
    source = read("app.js")
    layout = read("index.html")
    for removed in (
        "OPTION_DEFAULTS",
        "state.plan.options",
        "function syncOptions",
        "function readOptions",
        "run-options",
    ):
        assert removed not in source, f"flow-plan/3 has no options surface: {removed}"
    for removed_id in ("run-options", "opt-max-workers", "opt-retries", "opt-timeout"):
        assert f'id="{removed_id}"' not in layout, f"removed option control remains: {removed_id}"
    assert "flow-plan/3" in source


def test_parameter_edits_use_the_plan_not_overrides() -> None:
    source = read("app.js")
    plan_source = read("plan.js")
    assert "function paramDisplay" in plan_source
    assert "param?.read_only" in plan_source
    assert "const display = paramDisplay(param)" in source
    assert "input.disabled = !editable" in source
    assert "function buildParam(param, commit)" in source
    assert "param.editable" not in source
    assert "param.note" not in source
    for removed in ("reconcileOverrides", "deleteOverride", "state.overrides", "emptyOverrides"):
        assert removed not in source, f"stale override helper remains: {removed}"
    assert "param.value = value" in source


def test_node_edits_target_one_occurrence() -> None:
    source = read("app.js")
    assert "edits apply to all of them" not in source
    assert "candidate.name !== node.name" not in source
    assert "setNodeParamValue(node, param.name, value)" in source
    assert "setPolicyValue(node, key, parsed.value)" in source


def test_policy_editor_handles_boolean_and_numeric_fields(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = read("app.js")
    builder = function_body(source, "buildPolicyEditor")
    assert 'field.type === "boolean"' in builder
    assert 'input.type = "checkbox"' in builder
    assert 'input.checked = policy[key] === true' in builder

    script = tmp_path / "policy_fields.mjs"
    script.write_text(
        "function toNumber(text, integer) {\n"
        + function_body(source, "toNumber")
        + "\n}\nfunction parsePolicyField(value, field) {\n"
        + function_body(source, "parsePolicyField")
        + "\n}\nfunction setPolicyValue(node, key, value) {\n"
        + function_body(source, "setPolicyValue")
        + "\n}\n"
        + """
function check(condition, message) {
  if (!condition) throw new Error(message);
}
const boolField = { type: "boolean" };
const enabled = parsePolicyField(true, boolField);
const disabled = parsePolicyField(false, boolField);
check(
  enabled.value === true && typeof enabled.value === "boolean",
  "boolean true lost its type",
);
check(
  disabled.value === false && typeof disabled.value === "boolean",
  "boolean false lost its type",
);
const node = { policy: { retries: 0, retry_delay_seconds: 0.0, timeout: null } };
setPolicyValue(node, "save_payloads", enabled.value);
const wire = JSON.parse(JSON.stringify(node));
check(wire.policy.save_payloads === true, "policy did not serialize as a JSON boolean");

const intField = { type: "integer", minimum: 0, nullable: false };
const retries = parsePolicyField("2", intField);
check(retries.value === 2 && typeof retries.value === "number", "integer is not numeric");
check(parsePolicyField("2.5", intField).error === "not an integer", "fraction accepted as integer");
check(parsePolicyField("-1", intField).error, "negative integer accepted");
const numberField = { type: "number", minimum: 0, nullable: true };
const delay = parsePolicyField("0.5", numberField);
check(delay.value === 0.5 && typeof delay.value === "number", "number is not numeric");
check(parsePolicyField("", numberField).value === null, "nullable number did not clear to null");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"policy field coercion test failed:\n{proc.stderr}"


def test_edit_one_instance_leaves_sibling_unchanged(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = read("app.js")
    script = tmp_path / "instance_edit.mjs"
    script.write_text(
        "function setNodeParamValue(node, name, value) {\n"
        + function_body(source, "setNodeParamValue")
        + "\n}\nfunction setPolicyValue(node, key, value) {\n"
        + function_body(source, "setPolicyValue")
        + "\n}\n"
        + """
const first = {
  id: 1,
  name: "scale",
  instance: 1,
  params: [{ name: "factor", value: 1 }],
  policy: { retries: 0 },
};
const second = {
  id: 2,
  name: "scale",
  instance: 2,
  params: [{ name: "factor", value: 1 }],
  policy: { retries: 0 },
};
const plan = { nodes: [first, second] };
setNodeParamValue(plan.nodes[0], "factor", 10);
setPolicyValue(plan.nodes[0], "retries", 2);
if (first.params[0].value !== 10) throw new Error("selected param not updated");
if (first.policy.retries !== 2) throw new Error("selected policy not updated");
if (second.params[0].value !== 1) throw new Error("sibling param changed");
if (second.policy.retries !== 0) throw new Error("sibling policy changed");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"single-instance edit test failed:\n{proc.stderr}"


def test_synthetic_root_is_gui_only() -> None:
    html = read("index.html")
    app = read("app.js")
    graph = read("graph.js")

    # The root is synthesized in the view layer; the plan schema has no root.
    assert "export const ROOT_NODE_ID" in graph
    assert "export function withRootNode" in graph
    assert 'kind: "root"' in graph
    assert "rootEdges" in graph
    assert "from: ROOT_NODE_ID" in graph
    assert "to: node.id" in graph
    assert "plan.root" not in app
    assert "plan.root" not in graph

    # Apply selects the root and passes the flow label to the renderer.
    assert "ROOT_NODE_ID" in app
    assert "state.selectedKey = planHasKey(normalized, wanted) ? wanted : ROOT_NODE_ID" in app
    assert "rootLabel: state.flowName" in app

    # The standalone flow-inputs panel is replaced by the root node editor.
    for dead in ("root-editor", "root-node"):
        assert dead not in html
        assert dead not in app


@pytest.mark.parametrize("name", STATIC_FILES)
def test_no_toml_config_surface(name: str) -> None:
    source = read(name).lower()
    assert "toml" not in source, f"TOML surface remains in {name}"
    assert "save-config" not in source, f"save-config control remains in {name}"
    assert "config_file" not in source, f"config_file remains in {name}"
    assert "config_text" not in source, f"config_text remains in {name}"


def test_graph_layout_edge_cases(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    (tmp_path / "plan.js").write_text(read("plan.js"), encoding="utf-8")
    module = tmp_path / "graph.mjs"
    module.write_text(read("graph.js"), encoding="utf-8")
    script = tmp_path / "layout.mjs"
    script.write_text(
        f"""
import {{ computeLayout, withRootNode }} from {module.as_uri()!r};

function check(value, message) {{
  if (!value) throw new Error(message);
}}

const empty = computeLayout(null);
check(empty.nodes.length === 0 && empty.positions.size === 0, "empty plan");

const raw = {{
  parameters: [{{ name: "alpha", type: "int", value: 3 }}],
  nodes: [
    {{ id: 1, name: "entry" }},
    {{ id: 2, name: "dependent" }},
  ],
  edges: [{{ from: 1, to: 2 }}],
}};
const view = withRootNode(raw, "demo");
check(view !== raw && raw.nodes.length === 2, "withRootNode is non-destructive");
check(view.nodes.length === 3, "root appended");
const root = view.nodes.find((node) => node.id === "root");
check(root && root.kind === "root" && root.name === "demo", "root node shape");
check(root.params === raw.parameters, "root reuses plan parameters");
check(view.edges.some((edge) => edge.from === "root" && edge.to === 1), "root to entry");
check(!view.edges.some((edge) => edge.from === "root" && edge.to === 2), "only entry nodes");
const rooted = computeLayout(view);
check(rooted.positions.get("root").y < rooted.positions.get("1").y, "root above entry");
check(rooted.positions.get("1").y < rooted.positions.get("2").y, "entry above dependent");

const bare = withRootNode({{ parameters: [], nodes: [], edges: [] }}, "");
check(bare.nodes.length === 1 && bare.nodes[0].name === "Flow parameters", "bare root");

const one = computeLayout({{ nodes: [{{ id: 7, name: "solo" }}], edges: [] }});
const single = one.positions.get("7");
check(single && single.x === 0 && single.y === 0, "single node");

const plan = {{
  nodes: [
    {{ id: 3, name: "same" }},
    {{ id: 10, name: "same" }},
    {{ id: 42, name: "other" }},
  ],
  edges: [
    {{ from: 3, to: 10 }},
    {{ from: 10, to: 42 }},
  ],
}};
const laid = computeLayout(plan);
check(laid.positions.size === 3, "non-contiguous ids");
check(laid.positions.get("3").y < laid.positions.get("10").y, "dependency above dependent");
check(laid.positions.get("10").y < laid.positions.get("42").y, "transitive rank");

const alias = computeLayout({{
  nodes: [{{ id: 1, name: "a" }}, {{ id: 2, name: "b" }}],
  edges: [{{ source: 1, target: 2 }}],
}});
check(alias.links.length === 1, "source/target alias");
check(alias.links[0].source === "1" && alias.links[0].target === "2", "alias direction");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"graph layout test failed:\n{proc.stderr}"


def test_sample_plan_layers_follow_flow_plan_direction(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    (tmp_path / "plan.js").write_text(read("plan.js"), encoding="utf-8")
    module = tmp_path / "graph.mjs"
    module.write_text(read("graph.js"), encoding="utf-8")
    script = tmp_path / "sample_layout.mjs"
    script.write_text(
        f"""
import {{ readFileSync }} from "node:fs";
import {{ computeLayout, withRootNode }} from {module.as_uri()!r};

function check(value, message) {{
  if (!value) throw new Error(message);
}}

const plan = JSON.parse(readFileSync({str(SAMPLE_PLAN)!r}, "utf-8"));
const view = withRootNode(plan, "pipeline");
const layout = computeLayout(view);
const byKey = new Map(
  plan.nodes.map((node) => [`${{node.name}}#${{node.instance}}`, String(node.id)]),
);
function id(key) {{
  const found = key === "root" ? "root" : byKey.get(key);
  check(found, `missing node ${{key}}`);
  return found;
}}
function nodeY(key) {{
  const pos = layout.positions.get(id(key));
  check(pos, `missing position ${{key}}`);
  return pos.y;
}}
function link(fromKey, toKey) {{
  return layout.links.some((edge) =>
    edge.source === id(fromKey) && edge.target === id(toKey));
}}
function planEdge(fromKey, toKey) {{
  return view.edges.some((edge) =>
    String(edge.from) === id(fromKey) && String(edge.to) === id(toKey));
}}

const simulations = plan.parameters.find((param) => param.name === "simulations");
check(
  simulations && simulations.type === "int" && simulations.default === 2,
  "simulations root parameter",
);
const branches = plan.nodes
  .filter((node) => node.name === "simulate")
  .map((node) => node.instance);
check(branches.length === 2, "two simulate branches");
for (const instance of branches) {{
  const sim = "simulate#" + instance;
  const post = "postprocess#" + instance;
  check(byKey.has(sim), `missing ${{sim}}`);
  check(byKey.has(post), `missing ${{post}}`);
  check(planEdge("prepare_data#1", sim), `${{sim}} waits on prepare_data`);
  check(planEdge(sim, post), `${{post}} waits on ${{sim}}`);
  check(planEdge(post, "gather#1"), `gather waits on ${{post}}`);
  check(nodeY("prepare_data#1") < nodeY(sim), `prepare_data above ${{sim}}`);
  check(nodeY(sim) < nodeY(post), `${{sim}} above ${{post}}`);
  check(nodeY(post) < nodeY("gather#1"), `${{post}} above gather`);
  check(link("prepare_data#1", sim), `prepare_data -> ${{sim}} link`);
  check(link(sim, post), `${{sim}} -> ${{post}} link`);
  check(link(post, "gather#1"), `${{post}} -> gather link`);
  for (const other of branches) {{
    if (other === instance) continue;
    check(!link(sim, "postprocess#" + other), `${{sim}} cross-branch link`);
  }}
}}
check(nodeY("root") < nodeY("prepare_data#1"), "root above entry node");
const rootEdges = view.edges.filter((edge) => edge.from === "root");
check(
  rootEdges.length === 1 && String(rootEdges[0].to) === id("prepare_data#1"),
  "root edge points to entry node",
);
check(layout.links.length === 1 + branches.length * 3, "root plus branch links");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"sample plan layout test failed:\n{proc.stderr}"


def test_run_graph_dependencies_follow_flow_plan_direction(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    plan_uri = (STATIC / "plan.js").as_uri()
    run_uri = (STATIC / "run.js").as_uri()
    script = tmp_path / "run_graph.mjs"
    script.write_text(
        f'import {{ readFileSync }} from "node:fs";\n'
        f"import {{ buildRunState, computeRunStates }} from {run_uri!r};\n"
        f"import {{ nodeKey }} from {plan_uri!r};\n"
        f"const plan = JSON.parse(readFileSync({str(SAMPLE_PLAN)!r}, 'utf-8'));\n"
        + """
function check(value, message) {
  if (!value) throw new Error(message);
}
function key(name, instance) {
  const node = plan.nodes.find((entry) => entry.name === name && entry.instance === instance);
  check(node, `missing node ${name}#${instance}`);
  return nodeKey(node);
}
const prep = key("prepare_data", 1);
const sim1 = key("simulate", 1);
const sim2 = key("simulate", 2);
const post1 = key("postprocess", 1);
const post2 = key("postprocess", 2);
const gather = key("gather", 1);

const run = buildRunState(plan);
const deps = run.deps;
check(deps.get(prep).length === 0, "entry node has no dependencies");
for (const sim of [sim1, sim2]) {
  check(
    deps.get(sim).length === 1 && deps.get(sim)[0] === prep,
    "simulate depends on prepare_data",
  );
}
for (const post of [post1, post2]) {
  check(deps.get(post).length === 1, "postprocess has one dependency");
}
check(deps.get(post1)[0] === sim1, "postprocess #1 depends on simulate #1");
check(deps.get(post2)[0] === sim2, "postprocess #2 depends on simulate #2");
check(
  deps.get(gather).length === 2 &&
    deps.get(gather).includes(post1) &&
    deps.get(gather).includes(post2),
  "gather depends on both postprocess branches",
);
let states = computeRunStates(run);
check(states.get(prep) === "running", "entry node starts running");
check(
  ![sim1, sim2, post1, post2, gather].some((key) => states.has(key)),
  "dependents wait for dependencies",
);
run.outcomes.set(prep, "ok");
states = computeRunStates(run);
check(states.get(prep) === "ok", "prepare_data outcome kept");
check(
  states.get(sim1) === "running" && states.get(sim2) === "running",
  "both simulate branches become ready after prepare_data",
);
check(
  ![post1, post2, gather].some((key) => states.has(key)),
  "postprocess and gather wait for simulate",
);
run.outcomes.set(sim1, "ok");
states = computeRunStates(run);
check(states.get(post1) === "running", "postprocess #1 becomes ready after simulate #1");
check(!states.has(post2), "postprocess #2 waits for simulate #2");
check(!states.has(gather), "gather waits for both postprocess branches");
run.outcomes.set(sim2, "ok");
states = computeRunStates(run);
check(states.get(post2) === "running", "postprocess #2 becomes ready after simulate #2");
run.outcomes.set(post1, "ok");
run.outcomes.set(post2, "ok");
states = computeRunStates(run);
check(states.get(gather) === "running", "gather becomes ready after both postprocess branches");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"run graph orientation test failed:\n{proc.stderr}"
