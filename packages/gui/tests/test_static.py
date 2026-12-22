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
  downstreamNodeKeys,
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

const chain = {{
  nodes: [
    {{ id: 1, name: "upstream", path: ["root", "upstream"], instance: 1 }},
    {{ id: 2, name: "downstream", path: ["root", "downstream"], instance: 1 }},
    {{ id: 3, name: "target", path: ["root", "target"], instance: 1 }},
    {{ id: 4, name: "unrelated", path: ["root", "unrelated"], instance: 1 }},
  ],
  edges: [{{ from: 4, to: 1 }}, {{ from: 1, to: 2 }}, {{ from: 2, to: 3 }}],
}};
const affected = downstreamNodeKeys(chain, nodeKey(chain.nodes[0]));
check(affected.has(nodeKey(chain.nodes[0])), "edited occurrence not invalidated");
check(affected.has(nodeKey(chain.nodes[1])) && affected.has(nodeKey(chain.nodes[2])),
  "transitive downstream occurrence not invalidated");
check(!affected.has(nodeKey(chain.nodes[3])), "upstream unrelated value invalidated");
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
state.nodes = [{ name: "pipeline" }, { name: "inspect_pipeline" }];
check(planFlowName(plan), "pipeline", "hidden implementation children keep the path root");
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


def test_hidden_child_plan_import_evaluates_the_local_document(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = read("app.js")
    plan_uri = (STATIC / "plan.js").as_uri()
    script = tmp_path / "hidden_plan_import.mjs"
    script.write_text(
        f"import {{ SCHEMA_MARKER }} from {plan_uri!r};\n"
        "const ROOT_NODE_ID = 'root';\n"
        "const state = {\n"
        "  nodes: [{ name: 'pipeline' }, { name: 'inspect_pipeline' }],\n"
        "  flowName: null, flowFile: 'flows.py', plan: null, inspection: new Map(),\n"
        "  draft: false, planning: true, resolving: true, selectedKey: null,\n"
        "};\n"
        "const ui = { planStatus: { textContent: '' } };\n"
        "let artifactToken = 0;\n"
        "let nodeInventoryToken = 0;\n"
        "let inventoryReady = Promise.resolve();\n"
        "let planToken = 0;\n"
        "let applied = null;\n"
        "const requests = [];\n"
        "function planFlowName(plan) {\n"
        + function_body(source, "planFlowName")
        + "\n}\n"
        "async function importPlanText(text, label, artifactGeneration = null) {\n"
        + function_body(source, "importPlanText")
        + "\n}\n"
        + """
function showEvalError(text) { throw new Error(text); }
function hideEvalError() {}
function syncNodeSelection() {}
function applyPlan(plan, options) {
  applied = { plan, options };
  state.plan = plan;
  state.draft = options.draft;
  state.selectedKey = options.selectedKey;
}
function clearPlan() { throw new Error("valid import was cleared"); }
async function evaluate() {
  requests.push({ path: "/api/evaluate", payload: state.plan });
  state.draft = false;
}
async function postJson(path, payload) {
  requests.push({ path, payload });
  throw new Error(`unexpected engine request: ${path}`);
}
function check(value, message) { if (!value) throw new Error(message); }

const imported = {
  schema: SCHEMA_MARKER,
  parameters: [{ name: "simulations", type: "int", value: 4 }],
  nodes: [
    { name: "prepare_data", path: ["pipeline", "prepare_data"], instance: 1 },
    { name: "simulate", path: ["pipeline", "simulate"], instance: 1 },
  ],
  edges: [],
};
await importPlanText(JSON.stringify(imported), "plan.json", artifactToken);
check(state.flowName === "pipeline", "hidden-child root was not selected");
check(applied && applied.options.draft === true, "import is not an editable draft");
check(applied.options.status.includes("synchronizing"), "import status is not clear");
check(applied.plan.parameters[0].value === 4, "imported root input was lost");
check(applied.plan.nodes.length === 2, "root selection replaced the imported plan");
check(applied.plan.nodes[0].name === "prepare_data", "hidden child was lost");
check(state.planning === false && state.resolving === false, "old busy state survived import");
check(requests.length === 1 && requests[0].path === "/api/evaluate",
  "import did not reconcile through exactly one evaluation");
check(requests[0].payload.parameters[0].value === 4, "evaluation lost imported value");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"hidden-child plan import failed:\n{proc.stderr}"


def test_artifact_generation_drops_stale_display_and_import(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    source = read("app.js")
    assert "artifactToken += 1" in function_body(source, "resetForRoot")
    assert "viewed.token !== artifactToken" in source
    plan_uri = (STATIC / "plan.js").as_uri()
    script = tmp_path / "artifact_generation.mjs"
    script.write_text(
        f"import {{ SCHEMA_MARKER }} from {plan_uri!r};\n"
        "let artifactToken = 0;\n"
        "const state = { viewedFile: null, flowName: 'pipeline', flowFile: null, nodes: [] };\n"
        "let resolveRead = null;\n"
        "let releaseDiscovery = null;\n"
        "let nodeInventoryToken = 0;\n"
        "let inventoryReady = new Promise((resolve) => { releaseDiscovery = resolve; });\n"
        "let shown = 0;\n"
        "let applied = 0;\n"
        "let errors = 0;\n"
        "const ui = {\n"
        "  fileViewerPath: { textContent: '', title: '' },\n"
        "  fileViewerContent: { textContent: '' },\n"
        "  importViewedPlan: { classList: { toggle() {} } },\n"
        "  fileViewer: { open: false, showModal() { shown += 1; this.open = true; } },\n"
        "};\n"
        "function api() { return new Promise((resolve) => { resolveRead = resolve; }); }\n"
        "function showEvalError() { errors += 1; }\n"
        "async function openArtifact(path) {\n"
        + function_body(source, "openArtifact")
        + "\n}\n"
        "async function importPlanText(text, label, artifactGeneration = null) {\n"
        + function_body(source, "importPlanText")
        + "\n}\n"
        + """
function syncNodeSelection() {}
function applyPlan() { applied += 1; }
async function evaluate() { throw new Error("stale import evaluated"); }
function check(value, message) { if (!value) throw new Error(message); }

const pending = openArtifact("plan.json");
artifactToken += 1;
resolveRead({ path: "plan.json", content: '{"schema":"flow-plan/3"}' });
await pending;
check(shown === 0 && state.viewedFile === null, "stale artifact reopened the viewer");
check(errors === 0, "stale artifact displayed an error");

const generation = artifactToken;
const importing = importPlanText(
  JSON.stringify({ schema: SCHEMA_MARKER, parameters: [], nodes: [], edges: [] }),
  "plan.json",
  generation,
);
artifactToken += 1;
releaseDiscovery();
await importing;
check(applied === 0, "stale explicit import applied a plan");
check(errors === 0, "stale explicit import displayed an error");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"artifact generation test failed:\n{proc.stderr}"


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
        "  inspection: new Map(),\n"
        "};\n"
        "const ui = { planStatus: { textContent: '' } };\n"
        "let planToken = 0;\n"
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
        "function markAllInspectionStale() {}\n"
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
check(applied.options.status.includes("resolution"), "resolution status missing");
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
    assert 'id="plan"' not in html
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
    assert "ui.planFlow" not in source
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
    select_file = function_body(source, "selectFile")
    assert 'lower.endsWith(".py")' in select_file, "clicking .py must select the workflow"
    assert "await openArtifact(path)" in select_file
    assert "importPlanText" not in select_file, "clicking JSON must not implicitly import a plan"

    artifact = function_body(source, "openArtifact")
    assert "/api/file?path=" in artifact
    assert "ui.fileViewerContent.textContent = content" in artifact
    assert 'path.toLowerCase().endsWith(".json")' in artifact
    assert "importPlanText" not in artifact


def test_artifact_viewer_has_an_explicit_plan_import_action() -> None:
    html = read("index.html")
    source = read("app.js")
    for element_id in (
        "file-viewer",
        "file-viewer-path",
        "file-viewer-content",
        "import-viewed-plan",
        "close-file-viewer",
    ):
        assert f'id="{element_id}"' in html
    assert "Read-only file viewer" in html
    assert "Import flow-plan/3 plan" in html
    assert "Opening JSON shows data only" in html
    assert 'ui.importViewedPlan.addEventListener("click"' in source
    assert "importPlanText(viewed.content, viewed.path, viewed.token)" in source
    assert "document.schema !== SCHEMA_MARKER" in function_body(source, "importPlanText")


def test_finished_run_history_replays_results_and_logs() -> None:
    html = read("index.html")
    source = read("app.js")
    assert 'id="run-history"' in html
    assert 'id="run-identity"' in html
    assert 'api("/api/jobs")' in source
    assert "function refreshJobHistory" in source
    assert "function viewRun" in source
    assert "openStream(jobId, true)" in source
    assert 'ui.runHistory.addEventListener("change"' in source
    assert 'ui.runHistory.value = ""' in source, "Clear must allow reselecting the same run"
    assert '["execution status"' in source
    assert '["returned result"' in source
    assert '["log path"' in source
    assert "Open log" in source
    assert '["status", run?' not in source


def test_resolution_warning_states_side_effects() -> None:
    html = read("index.html")
    assert "Selective resolution can execute dependencies and write artifacts" in html
    assert "It does not write a run log." in html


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
    assert "No supported text files here." in source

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
    assert "node?.description" in source
    assert 'doc.className = "node-card-description"' in source
    assert 'label.textContent = "preview"' in source


def test_synchronized_plan_controller_and_request_races(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    html = read("index.html")
    source = read("app.js")
    plan_source = read("plan.js")

    assert 'id="plan"' not in html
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
    assert "function scheduleEvaluate" in source
    assert "replanTimer" in source
    assert "setTimeout" in source
    select_flow = function_body(source, "selectFlow")
    assert "applyPlan(buildRootPlan(card)" in select_flow
    assert "await evaluate()" in select_flow
    assert "ui.planFlow" not in source
    evaluate_body = function_body(source, "evaluate")
    assert 'postJson("/api/evaluate"' in evaluate_body
    assert "if (token !== planToken) return" in evaluate_body
    for editor in ("buildAutoResolveToggle", "renderNodeEditor", "buildPolicyEditor"):
        body = function_body(source, editor)
        assert "staleInspectionForKey(nodeKey(node))" in body
        assert "invalidatePendingWorkForNodeEdit()" in body
    import_body = function_body(source, "importPlanText")
    assert "inventoryGeneration !== nodeInventoryToken" in import_body
    assert "!state.flowName && !state.plan" in function_body(source, "discoverNodes")

    plan_uri = (STATIC / "plan.js").as_uri()
    functions = []
    for name, args in (
        ("selectedPlanNode", ""),
        ("planHasKey", "plan, key"),
        ("syncResolveButton", ""),
        ("runActive", ""),
        ("syncControls", ""),
        ("buildPayload", ""),
        ("applyPlan", "plan, options = {}"),
        ("selectNode", "key"),
        ("clearPlan", ""),
        ("staleInspectionForKey", "key"),
        ("clearReplanTimer", ""),
        ("scheduleEvaluate", ""),
        ("markAllInspectionStale", ""),
        ("invalidatePendingWorkForNodeEdit", ""),
        ("flowSelectionError", ""),
        ("planFlowName", "plan"),
        ("handleEvaluateResult", "result"),
        ("handleResolveResult", "result"),
        ("exportPlan", ""),
    ):
        functions.append(f"function {name}({args}) {{\n{function_body(source, name)}\n}}\n")
    for name, args in (
        ("discoverNodes", "path, token"),
        ("selectFlow", "name"),
        ("evaluate", ""),
        ("execute", ""),
        ("resolveSelectedNode", ""),
        ("loadNodeInventory", "path"),
        ("selectFile", "path"),
        ("importPlanText", "text, label, artifactGeneration = null"),
    ):
        functions.append(f"async function {name}({args}) {{\n{function_body(source, name)}\n}}\n")

    script = tmp_path / "synchronized_plan_controller.mjs"
    script.write_text(
        f"import {{ buildRootPlan, downstreamNodeKeys, indexResolved, nodeKey, normalizePlan, "
        f"planDocument, SCHEMA_MARKER }} from {plan_uri!r};\n"
        + """
const ROOT_NODE_ID = "root";
let activeBlock = null;
const state = {
  flowFile: "flows.py", flowName: null, nodes: [], plan: null,
  inspection: new Map(), draft: false, selectedKey: null,
  planning: false, resolving: false, source: null, jobId: null,
};
const ui = {
  planStatus: { textContent: "select a flow" },
  execute: { disabled: true },
  exportPlan: { disabled: true }, resolveNode: { disabled: true, textContent: "" },
  cancel: { classList: { contains(name) { return name === "hidden"; } } },
  graph: {},
  graphEmpty: {
    classList: { remove() {}, add() {} },
    textContent: "",
  },
  selectedNode: { textContent: "" },
  nodeEditor: {
    replaceChildren() { activeBlock = null; },
    querySelector() { return activeBlock; },
  },
};
let nodeInventoryToken = 1;
let planToken = 0;
let artifactToken = 0;
let inventoryReady = Promise.resolve();
const requests = [];
const errors = [];
let deferEvaluation = false;
let releaseEvaluation = null;
let deferResolution = false;
let releaseResolution = null;
let gateDiscovery = false;
const discoveryGates = [];
let replanTimer = null;
let timerSequence = 0;
const timers = new Map();
const timerDelays = [];
function setTimeout(callback, delay) {
  timerSequence += 1;
  timers.set(timerSequence, callback);
  timerDelays.push(delay);
  return timerSequence;
}
function clearTimeout(timer) {
  timers.delete(timer);
}
async function flushPromises() {
  for (let index = 0; index < 10; index += 1) await Promise.resolve();
}
async function runReplanTimer() {
  check(timers.size === 1, "expected one pending synchronization timer");
  const [timer, callback] = timers.entries().next().value;
  timers.delete(timer);
  callback();
  await flushPromises();
}
const pipeline = {
  name: "pipeline",
  params: [{ name: "n", type: "int", required: false, default: 2 }],
};
const other = { name: "other", params: [] };
const child = {
  id: 1, name: "child", path: ["pipeline", "child"], instance: 1,
  params: [], policy: {}, auto_resolve: false,
};
function planned(value, sourceNode = child) {
  return {
    schema: SCHEMA_MARKER,
    parameters: [{ name: "n", type: "int", required: false, default: 2, value }],
    nodes: [{ ...child, ...sourceNode }], edges: [],
  };
}
async function postJson(path, payload) {
  requests.push({ path, payload });
  if (path === "/api/discover") {
    if (gateDiscovery) return new Promise((resolve) => discoveryGates.push(resolve));
    return { ok: true, nodes: [pipeline] };
  }
  if (path === "/api/resolve") {
    if (deferResolution) {
      deferResolution = false;
      return new Promise((resolve) => { releaseResolution = resolve; });
    }
    return { ok: true, flow_name: "pipeline", plan: payload.plan, resolved: [] };
  }
  if (path !== "/api/evaluate") throw new Error(`unexpected request: ${path}`);
  if (deferEvaluation) {
    deferEvaluation = false;
    return new Promise((resolve) => { releaseEvaluation = resolve; });
  }
  const sourceNode = payload.plan.nodes[0] || child;
  return {
    ok: true,
    flow_name: "pipeline",
    plan: planned(payload.plan.parameters[0].value, sourceNode),
  };
}
function check(value, message) { if (!value) throw new Error(message); }
function engineRequestCount() {
  return requests.filter((request) => request.path !== "/api/discover").length;
}
function evaluationCount() {
  return requests.filter((request) => request.path === "/api/evaluate").length;
}
function syncNodeSelection() {}
function renderNodeCards() {}
function renderCurrentPlan() { syncControls(); }
let graphRenders = 0;
function renderGraphOnly() { graphRenders += 1; }
function renderGraph() {}
function renderTree() {}
function renderNodeEditor() {}
function selectGraphNode() {}
function renderWarnings() {}
function showEvalError(text) { errors.push(String(text)); }
function hideEvalError() {}
function validateRequiredInputs() { return []; }
function message(text, className) { return { text, className }; }
function buildInspectionDetails(info) {
  return info?.provisional ? { current: true, value: info.value } : { current: false };
}
"""
        + "\n".join(functions)
        + """
await discoverNodes("flows.py", 1);
check(state.flowName === "pipeline", "single root was not auto-selected");
check(evaluationCount() === 1, "single-root auto-selection did not evaluate automatically");
check(state.draft === false && state.plan.nodes.length === 1,
  "automatic selection did not synchronize the plan");
check(!requests.some((request) => ["/api/resolve", "/api/execute"].includes(request.path)),
  "automatic selection resolved or executed work");

state.flowName = null;
state.plan = null;
state.nodes = [pipeline, other];
await selectFlow("pipeline");
check(evaluationCount() === 2, "root-card selection did not evaluate automatically");
check(state.draft === false, "root-card selection left an unsynchronized plan");

const selectionRequests = requests.length;
selectNode(nodeKey(child));
check(state.selectedKey === nodeKey(child), "graph occurrence selection was lost");
check(requests.length === selectionRequests, "graph selection issued a request");

state.plan.parameters[0].value = 3;
scheduleEvaluate();
state.plan.parameters[0].value = 4;
scheduleEvaluate();
check(evaluationCount() === 2 && timers.size === 1,
  "root edits did not coalesce into one timer");
check(timerDelays.at(-1) === 300, "root edit debounce is not 300 ms");
check(state.draft === true && ui.execute.disabled && ui.exportPlan.disabled,
  "unsynchronized root edits did not disable controls");
const beforeWaitingRequests = requests.length;
await resolveSelectedNode();
await execute();
exportPlan();
check(requests.length === beforeWaitingRequests,
  "unsynchronized plan reached resolve or execute");
await runReplanTimer();
check(evaluationCount() === 3, "debounced edits did not issue one evaluation");
const latestEvaluation = requests.filter((request) => request.path === "/api/evaluate").at(-1);
check(latestEvaluation.payload.plan.parameters[0].value === 4,
  "debounce did not use latest root value");
check(state.draft === false && state.selectedKey === nodeKey(child),
  "successful sync lost the active occurrence");
check(ui.execute.disabled === false && ui.exportPlan.disabled === false,
  "current sync did not re-enable controls");

selectNode(nodeKey(child));
check(ui.resolveNode.disabled === false, "current graph node cannot be resolved");
const oldNodes = state.plan.nodes;
state.plan.parameters[0].value = 5;
scheduleEvaluate();
check(state.plan.nodes === oldNodes, "root edit discarded the inspectable graph");
deferEvaluation = true;
await runReplanTimer();
check(evaluationCount() === 4 && state.planning === true,
  "root synchronization did not start");
state.plan.parameters[0].value = 6;
scheduleEvaluate();
releaseEvaluation({ ok: true, flow_name: "pipeline", plan: planned(5) });
await flushPromises();
check(state.draft === true, "outdated completion cleared the current draft");
check(state.plan.parameters[0].value === 6, "outdated completion overwrote an edit");
check(ui.execute.disabled && ui.exportPlan.disabled, "outdated completion enabled controls");
await runReplanTimer();
check(evaluationCount() === 5, "latest root edit did not reconcile automatically");
check(state.draft === false && state.plan.parameters[0].value === 6,
  "current synchronization did not apply");

selectNode(nodeKey(child));
const editedNode = selectedPlanNode();
editedNode.params = [{ name: "gain", type: "float", value: 1 }];
editedNode.policy = { retries: 0 };
editedNode.auto_resolve = false;
const nonBusyToken = planToken;
invalidatePendingWorkForNodeEdit();
check(planToken === nonBusyToken && state.draft === false,
  "non-busy node edit changed current-plan state");

deferEvaluation = true;
scheduleEvaluate();
await runReplanTimer();
check(state.planning === true, "node-edit Plan synchronization did not start");
editedNode.params[0].value = 0.5;
invalidatePendingWorkForNodeEdit();
editedNode.policy.retries = 7;
invalidatePendingWorkForNodeEdit();
editedNode.auto_resolve = true;
invalidatePendingWorkForNodeEdit();
releaseEvaluation({ ok: true, flow_name: "pipeline", plan: planned(6) });
await flushPromises();
check(state.draft === true && state.planning === false,
  "node edit did not invalidate pending Plan");
check(editedNode.params[0].value === 0.5, "Plan completion overwrote node parameter");
check(editedNode.policy.retries === 7, "Plan completion overwrote retries=7");
check(editedNode.auto_resolve === true, "Plan completion overwrote auto_resolve");
check(ui.execute.disabled && ui.exportPlan.disabled,
  "node-edited pending Plan left stale controls enabled");
await runReplanTimer();
check(state.draft === false, "busy node edits did not reconcile automatically");
check(selectedPlanNode().params[0].value === 0.5 && selectedPlanNode().policy.retries === 7,
  "automatic reconciliation lost busy node edits");

selectNode(nodeKey(child));
const resolvedNode = selectedPlanNode();
deferResolution = true;
const nodeResolution = resolveSelectedNode();
check(state.resolving === true, "Resolve did not start");
resolvedNode.params[0].value = 0.25;
invalidatePendingWorkForNodeEdit();
resolvedNode.policy.retries = 9;
invalidatePendingWorkForNodeEdit();
resolvedNode.auto_resolve = false;
invalidatePendingWorkForNodeEdit();
releaseResolution({
  ok: true,
  flow_name: "pipeline",
  plan: planned(6, { ...child, auto_resolve: true }),
  resolved: [{
    name: "child", path: ["pipeline", "child"], instance: 1,
    provisional: true, value: "stale",
  }],
});
await nodeResolution;
check(state.draft === false && state.resolving === false,
  "Resolve edit invalidated plan currency instead of only outdated resolution");
check(timers.size === 0, "Resolve edit demanded an unnecessary plan synchronization");
check(resolvedNode.params[0].value === 0.25, "Resolve overwrote node parameter");
check(resolvedNode.policy.retries === 9, "Resolve overwrote node policy");
check(resolvedNode.auto_resolve === false, "Resolve overwrote auto_resolve");
check(state.inspection.get(nodeKey(child))?.stale === true,
  "outdated Resolve completion did not leave a stale overlay");
check(state.inspection.get(nodeKey(child))?.provisional === false,
  "stale Resolve value was presented as current");

const beforeResolvePlan = state.plan;
const beforeResolveEvaluations = evaluationCount();
deferResolution = true;
const successfulResolution = resolveSelectedNode();
check(state.plan === beforeResolvePlan, "Resolve replaced the plan before completion");
check(state.inspection.get(nodeKey(child))?.resolving === true,
  "Resolve did not expose its resolving overlay");
releaseResolution({
  ok: true,
  flow_name: "pipeline",
  plan: planned(6, resolvedNode),
  resolved: [{
    name: "child", path: ["pipeline", "child"], instance: 1,
    provisional: true, value: "artifact.json",
  }],
});
await successfulResolution;
check(state.plan !== beforeResolvePlan, "Resolve did not update the shared plan view");
check(state.selectedKey === nodeKey(child), "Resolve lost the active occurrence");
check(state.inspection.get(nodeKey(child))?.value === "artifact.json",
  "Resolve did not update the inspection overlay");
check(state.inspection.get(nodeKey(child))?.provisional === true,
  "resolved occurrence is not provisional");
check(!("provisional" in state.plan.nodes[0]) && !("resolved_value" in state.plan.nodes[0]),
  "resolution data leaked into flow-plan/3");
check(state.draft === false && state.resolving === false,
  "successful Resolve left plan or resolution busy");
check(evaluationCount() === beforeResolveEvaluations,
  "Resolve triggered an unnecessary plan evaluation");

const upstream = {
  id: 11, name: "upstream", path: ["pipeline", "upstream"], instance: 1,
  params: [], policy: {},
};
const downstream = {
  id: 12, name: "downstream", path: ["pipeline", "downstream"], instance: 1,
  params: [], policy: {},
};
const downstreamTarget = {
  id: 13, name: "target", path: ["pipeline", "target"], instance: 1,
  params: [], policy: {},
};
const unrelatedUpstream = {
  id: 14, name: "unrelated", path: ["pipeline", "unrelated"], instance: 1,
  params: [], policy: {},
};
applyPlan({
  schema: SCHEMA_MARKER,
  parameters: [],
  nodes: [upstream, downstream, downstreamTarget, unrelatedUpstream],
  edges: [
    { from: unrelatedUpstream.id, to: upstream.id },
    { from: upstream.id, to: downstream.id },
    { from: downstream.id, to: downstreamTarget.id },
  ],
}, { selectedKey: nodeKey(downstreamTarget) });
state.inspection = new Map([
  [nodeKey(upstream), { provisional: true, value: "upstream-old" }],
  [nodeKey(downstream), { provisional: true, value: "downstream-old" }],
  [nodeKey(downstreamTarget), { provisional: true, value: "target-old" }],
  [nodeKey(unrelatedUpstream), { provisional: true, value: "keep-current" }],
]);
activeBlock = {
  current: true,
  value: "target-old",
  replaceWith(replacement) { this.replacement = replacement; },
  remove() { this.removed = true; },
};
const rendersBeforeStale = graphRenders;
staleInspectionForKey(nodeKey(upstream));
for (const occurrence of [upstream, downstream, downstreamTarget]) {
  const info = state.inspection.get(nodeKey(occurrence));
  check(info.stale === true && info.provisional === false,
    `${occurrence.name} remained current after upstream edit`);
}
check(state.inspection.get(nodeKey(unrelatedUpstream)).provisional === true,
  "unrelated upstream resolved value was invalidated");
check(state.inspection.get(nodeKey(unrelatedUpstream)).value === "keep-current",
  "unrelated upstream resolved value changed");
check(activeBlock.replacement?.current === false,
  "active downstream resolved-value display was not replaced");
check(!("value" in activeBlock.replacement), "stale downstream value stayed visible");
check(graphRenders > rendersBeforeStale, "downstream graph classes were not refreshed");

state.flowName = null;
state.plan = null;
state.draft = false;
state.nodes = [];
state.selectedKey = null;
state.inspection = new Map();
gateDiscovery = true;
const firstDiscovery = discoverNodes("flows.py", ++nodeInventoryToken);
inventoryReady = firstDiscovery;
const imported = {
  schema: SCHEMA_MARKER,
  parameters: [{ name: "n", type: "int", required: false, default: 2, value: 9 }],
  nodes: [], edges: [],
};
const importing = importPlanText(JSON.stringify(imported), "nine.json");
const secondDiscovery = discoverNodes("flows.py", ++nodeInventoryToken);
inventoryReady = secondDiscovery;
check(discoveryGates.length === 2, "overlapping discoveries did not start");
discoveryGates[0]({ ok: true, nodes: [pipeline] });
await firstDiscovery;
discoveryGates[1]({ ok: true, nodes: [pipeline] });
await secondDiscovery;
await importing;
gateDiscovery = false;
check(state.flowName === "pipeline", "current discovery did not infer imported root");
check(state.plan.parameters[0].value === 9,
  "overlapping discovery/auto-selection replaced imported value 9");
check(state.draft === false, "overlap left imported plan unsynchronized");
const importedEvaluation = requests.filter((request) => request.path === "/api/evaluate").at(-1);
check(importedEvaluation.payload.plan.parameters[0].value === 9,
  "automatic import reconciliation did not evaluate value 9");

state.flowName = null;
const thirdDiscovery = discoverNodes("flows.py", ++nodeInventoryToken);
inventoryReady = thirdDiscovery;
await thirdDiscovery;
check(state.plan.parameters[0].value === 9,
  "single-node auto-selection replaced an existing imported draft");
check(state.flowName === null, "ambiguous imported draft was auto-selected");

state.flowFile = null;
state.flowName = null;
state.plan = null;
state.draft = false;
state.nodes = [];
state.selectedKey = null;
state.inspection = new Map();
state.planning = false;
state.resolving = false;
inventoryReady = Promise.resolve();
const beforePreFileImport = evaluationCount();
const preFileRequestStart = requests.length;
await importPlanText(JSON.stringify(imported), "pre-file.json");
check(evaluationCount() === beforePreFileImport,
  "import without a flow file evaluated before module selection");
check(state.plan.parameters[0].value === 9 && state.draft === true,
  "pre-file import did not retain its draft");
await selectFile("flows.py");
check(state.flowFile === "flows.py" && state.flowName === "pipeline",
  "file selection did not infer the imported root");
check(state.plan.parameters[0].value === 9 && state.draft === false,
  "file selection replaced imported value 9 with defaults");
check(evaluationCount() === beforePreFileImport + 1,
  "pre-file import did not evaluate exactly once after discovery");
const preFileEvaluation = requests.filter((request) => request.path === "/api/evaluate").at(-1);
check(preFileEvaluation.payload.plan.parameters[0].value === 9,
  "post-discovery evaluation lost imported value 9");
check(!requests.slice(preFileRequestStart).some((request) =>
  ["/api/resolve", "/api/execute"].includes(request.path)),
  "selection/import synchronized through resolve or execute");
""",
        encoding="utf-8",
    )
    proc = subprocess.run([node, str(script)], capture_output=True, text=True)
    assert proc.returncode == 0, f"synchronized plan controller test failed:\n{proc.stderr}"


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
import {{ buildGraphView, computeLayout, withRootNode }} from {module.as_uri()!r};
import {{ nodeKey }} from {(STATIC / "plan.js").as_uri()!r};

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

const overlayPlan = {{
  parameters: [],
  nodes: [
    {{ id: 1, name: "resolved", path: ["root", "resolved"], instance: 1 }},
    {{ id: 2, name: "unresolved", path: ["root", "unresolved"], instance: 1 }},
    {{ id: 3, name: "resolving", path: ["root", "resolving"], instance: 1 }},
    {{ id: 4, name: "stale", path: ["root", "stale"], instance: 1 }},
    {{ id: 5, name: "frontier", path: ["root", "frontier"], instance: 1 }},
  ],
  edges: [],
}};
const overlayEntries = new Map();
for (const [name, info] of [
  ["resolved", {{ provisional: true }}],
  ["unresolved", {{ provisional: false }}],
  ["resolving", {{ resolving: true }}],
  ["stale", {{ stale: true }}],
]) {{
  const occurrence = overlayPlan.nodes.find((node) => node.name === name);
  overlayEntries.set(nodeKey(occurrence), info);
}}
const overlay = buildGraphView(overlayPlan, {{ inspection: overlayEntries }});
for (const name of ["resolved", "unresolved", "resolving", "stale", "frontier"]) {{
  const node = overlay.nodes.find((entry) => entry.name === name);
  const expected = name === "frontier" ? "unresolved" : name;
  check(node.inspectionState === expected, `${{name}} overlay state`);
  check(!("inspectionState" in overlayPlan.nodes.find((entry) => entry.name === name)),
    "overlay leaked into plan data");
}}
check(overlay.nodes.find((node) => node.name === "resolved").provisional === true,
  "provisional resolved state lost");
check(overlay.nodes.find((node) => node.kind === "root").inspectionState === null,
  "root gained resolution state");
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
