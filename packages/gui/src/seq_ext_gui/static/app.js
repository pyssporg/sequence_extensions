// Browser UI for the sequence_extensions flow engine. Vanilla ES module.
// All engine-provided text is inserted with textContent; there is no innerHTML.

import {
  fitGraph,
  inspectionStatus,
  renderGraph,
  selectGraphNode,
  setGraphNodeStates,
} from "./graph.js";
import {
  editedParamValue,
  indexResolved,
  nodeKey,
  occurrenceParams,
  paramDisplay,
  planDocument,
  planOccurrences,
  SCHEMA_MARKER,
  upsertOverride,
} from "./plan.js";
import {
  applyRunRecord as applyRunStateRecord,
  buildRunState,
  computeRunStates,
} from "./run.js";

const $ = (id) => document.getElementById(id);

const ui = {
  health: $("health"),
  projectRoot: $("project-root"),
  openRoot: $("open-root"),
  rootStatus: $("root-status"),
  fileList: $("file-list"),
  nodeInventory: $("node-inventory"),
  fileViewer: $("file-viewer"),
  fileViewerPath: $("file-viewer-path"),
  fileViewerContent: $("file-viewer-content"),
  importViewedPlan: $("import-viewed-plan"),
  closeFileViewer: $("close-file-viewer"),

  planStatus: $("plan-status"),
  importPlan: $("import-plan"),
  exportPlan: $("export-plan"),
  planFile: $("plan-file"),
  evalError: $("eval-error"),
  warnings: $("warnings"),
  graph: $("graph"),
  graphEmpty: $("graph-empty"),
  fitGraph: $("fit-graph"),
  execute: $("execute"),
  cancel: $("cancel"),
  selectedNode: $("selected-node"),
  resolveNode: $("resolve-node"),
  nodeEditor: $("node-editor"),
  jobStatus: $("job-status"),
  runHistory: $("run-history"),
  runIdentity: $("run-identity"),
  resultBanner: $("result-banner"),
  log: $("log-console"),
  clearLog: $("clear-log"),
};

const PUT_METHOD = "PUT";

const state = {
  projectRoot: "",
  children: new Map(),
  expanded: new Set(),
  pending: new Set(),
  errors: new Map(),
  flowFile: null,
  flowName: null,
  viewedFile: null,
  schema: null,
  nodes: [],
  plan: null,
  planSynchronized: false,
  rootInputs: null,
  inspection: new Map(),
  draft: false,
  selectedKey: null,
  planning: false,
  resolving: false,
  jobId: null,
  source: null,
  run: null,
  runRecords: [],
  viewedJobId: null,
};

let widgetSeq = 0;
let nodeInventoryToken = 0;
let inventoryReady = Promise.resolve();
let treeToken = 0;
let planToken = 0;
let artifactToken = 0;
let historyToken = 0;
let runViewToken = 0;
let replanTimer = null;

function clearReplanTimer() {
  if (replanTimer !== null) {
    clearTimeout(replanTimer);
    replanTimer = null;
  }
}

function nextId(prefix) {
  widgetSeq += 1;
  return `${prefix}-${widgetSeq}`;
}

async function api(path, init = {}) {
  const response = await fetch(path, init);
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }
  if (!response.ok) {
    const detail =
      typeof data === "string" ? data : data?.detail != null ? JSON.stringify(data.detail) : text;
    const error = new Error(
      `${response.status} ${response.statusText}${detail ? `: ${detail}` : ""}`,
    );
    error.status = response.status;
    throw error;
  }
  return data;
}

function postJson(path, payload) {
  return api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

function putJson(path, payload) {
  return api(path, {
    method: PUT_METHOD,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

// ---------------------------------------------------------------- startup ----

async function boot() {
  try {
    const health = await api("/api/health");
    state.projectRoot = health.project_root || "";
    ui.projectRoot.value = state.projectRoot;
    ui.health.textContent = `ok · v${health.version ?? "?"} · ${state.projectRoot}`;
    ui.health.classList.remove("bad");
  } catch (error) {
    ui.health.textContent = `backend unreachable: ${error.message}`;
    ui.health.classList.add("bad");
  }
  try {
    state.schema = await api("/api/schema");
  } catch {
    state.schema = null;
  }
  syncRootButton();
  await refreshTree();
  await refreshJobHistory();
}

// ---------------------------------------------------------- project files ----

async function readDir(path) {
  const data = await api(`/api/tree?path=${encodeURIComponent(path)}`);
  return Array.isArray(data?.entries) ? data.entries : [];
}

async function fetchDir(path, token) {
  if (state.children.has(path)) return state.children.get(path);
  const entries = await readDir(path);
  if (token !== treeToken) return null;
  state.children.set(path, entries);
  return entries;
}

async function toggleDir(path) {
  if (state.expanded.has(path)) {
    state.expanded.delete(path);
    renderTree();
    focusPath(path);
    return;
  }
  state.expanded.add(path);
  state.errors.delete(path);
  if (!state.children.has(path)) {
    const token = treeToken;
    state.pending.add(path);
    renderTree();
    try {
      await fetchDir(path, token);
    } catch (error) {
      if (token === treeToken) {
        state.errors.set(path, error.message);
      }
    } finally {
      if (token === treeToken) state.pending.delete(path);
    }
    if (token !== treeToken) return;
  }
  renderTree();
  focusPath(path);
}

async function refreshTree() {
  const token = ++treeToken;
  const dirs = ["", ...state.expanded];
  const results = await Promise.all(
    dirs.map(async (path) => {
      try {
        return { path, entries: await readDir(path) };
      } catch (error) {
        return { path, error };
      }
    }),
  );
  if (token !== treeToken) return;
  for (const result of results) {
    state.pending.delete(result.path);
    if (result.error) {
      state.errors.set(result.path, result.error.message);
      if (!result.path) state.children.delete("");
    } else {
      state.errors.delete(result.path);
      state.children.set(result.path, result.entries);
    }
  }
  renderTree();
}

function resetTree() {
  treeToken += 1;
  state.children.clear();
  state.expanded.clear();
  state.pending.clear();
  state.errors.clear();
  ui.fileList.replaceChildren();
}

function renderTree() {
  ui.fileList.replaceChildren();
  const entries = state.children.get("");
  if (entries === undefined) {
    const error = state.errors.get("");
    ui.fileList.append(message(`Cannot list files: ${error || "unknown error"}`, "error"));
    return;
  }
  if (!entries.length) {
    ui.fileList.append(message("No supported text files here.", "empty"));
    return;
  }
  appendEntries(entries, 0);
}

function appendEntries(entries, depth) {
  for (const entry of entries) {
    const isDir = entry.kind === "dir";
    const selected = !isDir && entry.path === state.flowFile;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "file-entry";
    button.dataset.path = entry.path;
    button.dataset.kind = entry.kind;
    button.setAttribute("role", "treeitem");
    button.setAttribute("aria-level", String(depth + 1));
    button.style.paddingLeft = `${6 + 12 * depth}px`;
    if (isDir) {
      const open = state.expanded.has(entry.path);
      button.setAttribute("aria-expanded", open ? "true" : "false");
    } else {
      button.setAttribute("aria-selected", selected ? "true" : "false");
      if (selected) button.classList.add("selected");
    }
    const glyph = document.createElement("span");
    glyph.className = "glyph";
    glyph.textContent = isDir ? (state.expanded.has(entry.path) ? "▾" : "▸") : "·";
    const name = document.createElement("span");
    name.textContent = entry.name;
    button.append(glyph, name);
    ui.fileList.append(button);

    if (!isDir || !state.expanded.has(entry.path)) continue;
    if (state.pending.has(entry.path)) {
      ui.fileList.append(treeNote("loading…", depth + 1, "tree-note muted"));
      continue;
    }
    const error = state.errors.get(entry.path);
    if (error) {
      ui.fileList.append(treeNote(`Cannot list: ${error}`, depth + 1, "tree-error"));
      continue;
    }
    const children = state.children.get(entry.path);
    if (children === undefined) {
      ui.fileList.append(treeNote("Not loaded.", depth + 1, "tree-note muted"));
    } else if (!children.length) {
      ui.fileList.append(treeNote("No supported text files here.", depth + 1, "tree-note empty"));
    } else {
      appendEntries(children, depth + 1);
    }
  }
}

function treeNote(text, depth, className) {
  const node = message(text, className);
  node.style.paddingLeft = `${24 + 12 * depth}px`;
  return node;
}

function focusPath(path) {
  for (const button of ui.fileList.querySelectorAll("button[data-path]")) {
    if (button.dataset.path === path) {
      button.focus();
      return;
    }
  }
}

// -------------------------------------------------------------- project root ----

function setRootStatus(text, tone) {
  ui.rootStatus.textContent = text || "";
  ui.rootStatus.classList.toggle("ok", tone === "ok");
  ui.rootStatus.classList.toggle("bad", tone === "error");
}

function runActive() {
  return (
    state.source !== null ||
    state.jobId !== null ||
    !ui.cancel.classList.contains("hidden") ||
    state.planning ||
    state.resolving
  );
}

function setRootBusy(busy) {
  ui.openRoot.disabled = busy;
}

function lockRootForRun() {
  setRootBusy(true);
  setRootStatus("cancel or wait for the run to finish", "error");
}

function unlockRootAfterRun() {
  setRootBusy(runActive());
  if (!runActive() && ui.runHistory.options.length > 1) ui.runHistory.disabled = false;
  if (ui.rootStatus.textContent.includes("wait for the run to finish")) {
    setRootStatus("");
  }
}

function normalizedRoot(value) {
  return String(value ?? "").trim().replace(/\/+$/, "");
}

// One button opens a typed root and reloads the tree when the path is unchanged.
function syncRootButton() {
  const same =
    normalizedRoot(state.projectRoot) !== "" &&
    normalizedRoot(ui.projectRoot.value) === normalizedRoot(state.projectRoot);
  ui.openRoot.textContent = same ? "Refresh" : "Open";
  ui.openRoot.title = same
    ? "Reload the project file tree"
    : "Open this project root";
}

async function switchRoot() {
  if (runActive()) {
    setRootStatus("cancel or wait for the run to finish", "error");
    return;
  }
  const path = ui.projectRoot.value.trim();
  if (!path) {
    setRootStatus("enter an absolute path", "error");
    return;
  }
  if (normalizedRoot(path) === normalizedRoot(state.projectRoot)) {
    setRootStatus("refreshing…");
    await refreshTree();
    setRootStatus("project files refreshed", "ok");
    return;
  }

  setRootBusy(true);
  setRootStatus("switching…");
  try {
    const health = await putJson("/api/root", { path });
    const root = health?.project_root || path;
    state.projectRoot = root;
    ui.projectRoot.value = root;
    syncRootButton();
    ui.health.textContent = `ok · v${health?.version ?? "?"} · ${root}`;
    ui.health.classList.remove("bad");
    resetForRoot();
    setRootStatus("project root updated", "ok");
    await refreshTree();
    await refreshJobHistory();
  } catch (error) {
    setRootStatus(`switch failed: ${error.message}`, "error");
  } finally {
    setRootBusy(runActive());
  }
}

function resetForRoot() {
  resetTree();
  artifactToken += 1;
  runViewToken += 1;
  historyToken += 1;
  state.viewedFile = null;
  state.viewedJobId = null;
  state.run = null;
  if (ui.fileViewer.open) ui.fileViewer.close();
  setHistoryMessage("No finished runs");
  ui.runIdentity.textContent = "";
  ui.runIdentity.title = "";
  state.flowFile = null;
  state.flowName = null;
  state.nodes = [];
  nodeInventoryToken += 1;
  renderNodeCards("Select a .py file to list nodes.");
  ui.planFile.value = "";
  clearPlan();
  ui.log.replaceChildren();
  ui.resultBanner.classList.add("hidden");
  ui.resultBanner.replaceChildren();
  setJobStatus("idle");
  hideEvalError();
  renderWarnings([]);
}

function message(text, className) {
  const node = document.createElement("p");
  node.className = className || "muted";
  node.textContent = text;
  return node;
}

// --------------------------------------------------------------- selection ----

async function selectFile(path) {
  const lower = path.toLowerCase();
  if (lower.endsWith(".py")) {
    const importedBeforeSelection = !state.flowFile && state.draft ? state.plan : null;
    if (state.flowFile !== path) {
      state.flowFile = path;
      state.flowName = null;
      hideEvalError();
      renderWarnings([]);
      clearPlan();
      if (importedBeforeSelection) {
        applyPlan(importedBeforeSelection, {
          status: "synchronizing imported plan…",
          selectedKey: nodeKey(importedBeforeSelection.root),
          synchronized: false,
          draft: true,
        });
      }
    }
    renderTree();
    await loadNodeInventory(path);
    if (importedBeforeSelection) {
      state.flowName = state.plan.root.name;
      syncNodeSelection();
      renderCurrentPlan();
      await evaluate();
    }
    return;
  }
  await openArtifact(path);
}

async function openArtifact(path) {
  const token = ++artifactToken;
  try {
    const data = await api(`/api/file?path=${encodeURIComponent(path)}`);
    if (token !== artifactToken) return;
    const content = String(data?.content ?? "");
    state.viewedFile = { path: data?.path || path, content, token };
    ui.fileViewerPath.textContent = state.viewedFile.path;
    ui.fileViewerPath.title = state.viewedFile.path;
    ui.fileViewerContent.textContent = content;
    ui.importViewedPlan.classList.toggle("hidden", !path.toLowerCase().endsWith(".json"));
    if (!ui.fileViewer.open) ui.fileViewer.showModal();
  } catch (error) {
    if (token === artifactToken) showEvalError(`Cannot open ${path}: ${error.message}`);
  }
}

function clearPlan() {
  planToken += 1;
  clearReplanTimer();
  state.plan = null;
  state.planSynchronized = false;
  state.rootInputs = null;
  state.inspection = new Map();
  state.draft = false;
  state.planning = false;
  state.resolving = false;
  state.selectedKey = null;
  ui.graphEmpty.classList.remove("hidden");
  ui.graphEmpty.textContent = "Select a flow to build its plan";
  ui.selectedNode.textContent = "none";
  ui.nodeEditor.replaceChildren(message("Select a node in the graph.", "muted"));
  ui.planStatus.textContent = "select a flow";
  renderGraph(ui.graph, null);
  syncControls();
}

async function selectFlow(name) {
  const value = name || "";
  if (value === (state.flowName || "")) return;
  state.flowName = value || null;
  syncNodeSelection();
  const card = state.nodes.find((node) => String(node?.name ?? "") === value);
  if (!card) {
    clearPlan();
    return;
  }
  planToken += 1;
  state.planning = false;
  state.resolving = false;
  state.plan = null;
  state.planSynchronized = false;
  state.rootInputs = (Array.isArray(card.params) ? card.params : []).map((param) => ({
    ...param,
    value: planDocument(param.default ?? null),
  }));
  state.draft = true;
  state.selectedKey = nodeKey({ name: card.name, path: [card.name], instance: 1 });
  state.inspection = new Map();
  ui.planStatus.textContent = "building plan…";
  renderCurrentPlan();
  await evaluate();
}

function syncNodeSelection() {
  for (const card of ui.nodeInventory.querySelectorAll(".node-card")) {
    const selected = card.dataset.nodeName === state.flowName;
    card.classList.toggle("selected", selected);
    card.setAttribute("aria-selected", selected ? "true" : "false");
  }
}

function flowSelectionError() {
  if (state.flowName) return null;
  const count = Array.isArray(state.nodes) ? state.nodes.length : 0;
  return count > 1 ? `Select a flow node first (${count} available).` : "Select a flow node first.";
}

// ---------------------------------------------------------- node inventory ----

async function loadNodeInventory(path) {
  const token = ++nodeInventoryToken;
  state.nodes = [];
  renderNodeCards("Loading nodes…");
  inventoryReady = discoverNodes(path, token);
  await inventoryReady;
}

async function discoverNodes(path, token) {
  try {
    const data = await postJson("/api/discover", { flow_file: path });
    if (token !== nodeInventoryToken) return;
    if (!data || data.ok === false || data.error) {
      const error = data?.error ? String(data.error) : "No nodes found.";
      state.nodes = [];
      renderNodeCards(error, "error");
      return;
    }
    state.nodes = Array.isArray(data.nodes) ? data.nodes : [];
    renderNodeCards();
    if (state.nodes.length === 1 && !state.flowName && !state.plan) {
      await selectFlow(state.nodes[0].name);
    }
  } catch (error) {
    if (token !== nodeInventoryToken) return;
    state.nodes = [];
    renderNodeCards(`Cannot discover nodes: ${error.message}`, "error");
  }
}

function renderNodeCards(emptyText, emptyClass) {
  ui.nodeInventory.replaceChildren();
  const nodes = Array.isArray(state.nodes) ? state.nodes : [];
  if (!nodes.length) {
    ui.nodeInventory.append(message(emptyText || "No nodes found.", emptyClass || "muted"));
    return;
  }
  for (const node of nodes) {
    ui.nodeInventory.append(buildNodeCard(node));
  }
}

function buildNodeCard(node) {
  const card = document.createElement("button");
  card.type = "button";
  card.className = "node-card";
  card.setAttribute("role", "option");
  const name = String(node?.name ?? "");
  card.setAttribute("data-node-name", name);

  const nameNode = document.createElement("span");
  nameNode.className = "node-card-name";
  nameNode.textContent = name;
  card.append(nameNode);

  const summary = String(node?.summary ?? "").trim();
  if (summary) {
    const doc = document.createElement("span");
    doc.className = "node-card-doc";
    doc.textContent = summary;
    card.append(doc);
  }

  const description = String(node?.description ?? "").trim();
  if (description) {
    const doc = document.createElement("span");
    doc.className = "node-card-description";
    doc.textContent = description;
    card.append(doc);
  }

  const signature = document.createElement("span");
  signature.className = "node-card-sig";
  const label = document.createElement("span");
  label.className = "node-card-label";
  label.textContent = "preview";
  const code = document.createElement("code");
  code.textContent = String(node?.signature ?? "");
  signature.append(label, code);
  card.append(signature);

  const selected = name === state.flowName;
  if (selected) card.classList.add("selected");
  card.setAttribute("aria-selected", selected ? "true" : "false");
  card.addEventListener("click", () => selectFlow(name));
  return card;
}

// ------------------------------------------------------------------- plan ----

function selectedPlanNode() {
  if (!state.plan || !state.selectedKey) return null;
  return planOccurrences(state.plan).find((node) => nodeKey(node) === state.selectedKey) || null;
}

function planHasKey(plan, key) {
  return planOccurrences(plan).some((node) => nodeKey(node) === key);
}

function syncResolveButton() {
  const node = selectedPlanNode();
  const enabled = Boolean(
    state.plan && !state.draft && !state.planning && !state.resolving && node,
  );
  ui.resolveNode.disabled = !enabled;
  ui.resolveNode.textContent = state.resolving ? "Resolving…" : "Resolve node";
}

function syncControls() {
  const hasPlan = Boolean(state.plan);
  const busy = state.planning || state.resolving;
  const active = runActive();
  ui.execute.disabled = !hasPlan || state.draft || busy || active;
  ui.exportPlan.disabled = !hasPlan || state.draft || busy;
  syncResolveButton();
}

function renderGraphOnly() {
  if (!state.plan) {
    renderGraph(ui.graph, null);
    return;
  }
  ui.graphEmpty.classList.add("hidden");
  renderGraph(ui.graph, state.plan, {
    onSelect: selectNode,
    onResolve: resolveNodeByKey,
    selectedKey: state.selectedKey,
    inspection: state.inspection,
    emptyText: state.planning ? "Synchronizing plan…" : "Root flow — no child nodes.",
  });
}

function renderCurrentPlan() {
  renderGraphOnly();
  renderNodeEditor();
  syncControls();
}

function markAllInspectionStale() {
  for (const [key, info] of state.inspection) {
    state.inspection.set(key, {
      ...info,
      provisional: false,
      resolving: false,
      stale: true,
    });
  }
}

function staleInspectionForKey(key) {
  const affected = downstreamNodeKeys(state.plan, key);
  let changed = false;
  for (const affectedKey of affected) {
    const info = state.inspection.get(affectedKey);
    if (!info) continue;
    state.inspection.set(affectedKey, {
      ...info,
      provisional: false,
      resolving: false,
      stale: true,
    });
    changed = true;
  }
  if (!changed) return;

  if (affected.has(state.selectedKey)) {
    const block = ui.nodeEditor.querySelector(".resolved-value");
    const replacement = buildInspectionDetails(state.inspection.get(state.selectedKey));
    if (block) {
      if (replacement) block.replaceWith(replacement);
      else block.remove();
    }
  }
  renderGraphOnly();
}

function buildPayload(document = undefined) {
  const current = document === undefined
    ? (state.plan ? planDocument(state.plan) : null)
    : planDocument(document);
  return {
    flow_file: state.flowFile,
    flow_name: state.flowName || null,
    plan: current,
    root_inputs: current
      ? null
      : Object.fromEntries((state.rootInputs || []).map((param) => [param.name, param.value])),
  };
}

function applyPlan(plan, options = {}) {
  const document = planDocument(plan);
  state.plan = document;
  state.rootInputs = null;
  state.draft = options.draft === true;
  state.planSynchronized = options.synchronized !== false;
  if (options.inspection instanceof Map) state.inspection = options.inspection;
  const rootKey = document?.root ? nodeKey(document.root) : null;
  const wanted = options.selectedKey ?? rootKey;
  state.selectedKey = planHasKey(document, wanted) ? wanted : rootKey;
  ui.planStatus.textContent = options.status || `${SCHEMA_MARKER} · synchronized`;
  renderCurrentPlan();
}

async function importPlanText(text, label, artifactGeneration = null) {
  if (artifactGeneration !== null && artifactGeneration !== artifactToken) return;
  let document;
  try {
    document = JSON.parse(text);
  } catch (error) {
    showEvalError(`Cannot import ${label}: invalid JSON (${error.message})`);
    return;
  }
  const version = document?.schema;
  if (version !== SCHEMA_MARKER) {
    showEvalError(
      `Cannot import ${label}: unsupported plan version ${JSON.stringify(version ?? null)}; only "${SCHEMA_MARKER}" is supported.`,
    );
    return;
  }

  let inventoryGeneration = nodeInventoryToken;
  do {
    inventoryGeneration = nodeInventoryToken;
    await inventoryReady;
    if (artifactGeneration !== null && artifactGeneration !== artifactToken) return;
  } while (inventoryGeneration !== nodeInventoryToken);

  const rootName = document.root?.name;
  if (rootName && state.flowName && rootName !== state.flowName) {
    showEvalError(
      `Selected flow ${JSON.stringify(state.flowName)} does not match document root ${JSON.stringify(rootName)}.`,
    );
    return;
  }
  if (rootName) state.flowName = rootName;
  planToken += 1;
  state.planning = false;
  state.resolving = false;
  state.inspection = new Map();
  hideEvalError();
  try {
    applyPlan(document, {
      status: "synchronizing imported plan…",
      selectedKey: document.root ? nodeKey(document.root) : null,
      synchronized: false,
      draft: true,
    });
  } catch (error) {
    clearPlan();
    showEvalError(`Cannot import ${label}: unsafe local plan render (${error.message}).`);
    return;
  }
  if (!state.flowFile) {
    showEvalError("Select a .py flow file to synchronize the imported plan.");
    return;
  }
  await evaluate();
}

function exportPlan() {
  if (state.draft || state.planning) {
    showEvalError("Wait for the current plan synchronization before exporting.");
    return;
  }
  if (!state.plan) {
    showEvalError("Nothing to export: select a flow or import a plan first.");
    return;
  }
  const text = JSON.stringify(planDocument(state.plan), null, 2);
  const blob = new Blob([text], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "plan.json";
  document.body.append(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function validateRequiredInputs() {
  const missing = [];
  const parameters = state.plan?.parameters || state.rootInputs || [];
  for (const param of parameters) {
    if (!param.required) continue;
    const value = param.value;
    if (value === undefined || value === null) {
      missing.push(param.name);
      continue;
    }
    if (typeof value === "string" && value.trim() === "") {
      missing.push(param.name);
      continue;
    }
    const path = pathValue(value);
    if (path !== null && path.trim() === "") {
      missing.push(param.name);
    }
  }
  return missing;
}

function scheduleEvaluate() {
  planToken += 1;
  clearReplanTimer();
  state.draft = true;
  state.planning = false;
  state.resolving = false;
  state.planSynchronized = false;
  state.inspection = new Map();
  ui.planStatus.textContent = "edited · unvalidated";
  renderGraphOnly();
  syncControls();
  replanTimer = setTimeout(() => {
    replanTimer = null;
    evaluate();
  }, 300);
}

function invalidatePendingWorkForNodeEdit() {
  state.planSynchronized = false;
  if (state.planning || state.draft) {
    scheduleEvaluate();
    return;
  }
  if (!state.resolving) {
    ui.planStatus.textContent = "edited · unvalidated";
    syncControls();
    return;
  }
  planToken += 1;
  state.resolving = false;
  markAllInspectionStale();
  ui.planStatus.textContent = "edited · unvalidated";
  renderGraphOnly();
  syncControls();
}

async function evaluate(document = undefined) {
  if (state.planning || state.resolving) return;
  clearReplanTimer();
  if (!state.flowFile) {
    showEvalError("Select a .py flow file first.");
    return;
  }
  const selectionError = flowSelectionError();
  if (selectionError) {
    showEvalError(selectionError);
    return;
  }
  hideEvalError();
  const missing = validateRequiredInputs();
  if (missing.length) {
    state.draft = true;
    state.planSynchronized = false;
    ui.planStatus.textContent = `${SCHEMA_MARKER} · root inputs required`;
    showEvalError(`Missing required flow parameter(s): ${missing.join(", ")}`);
    syncControls();
    return;
  }
  const token = ++planToken;
  state.draft = true;
  state.planSynchronized = false;
  state.planning = true;
  ui.planStatus.textContent = "synchronizing plan…";
  syncControls();
  try {
    const result = await postJson("/api/evaluate", buildPayload(document));
    if (token !== planToken) return;
    handleEvaluateResult(result);
  } catch (error) {
    if (token !== planToken) return;
    showEvalError(`Plan synchronization failed: ${error.message}`);
    ui.planStatus.textContent = `${SCHEMA_MARKER} · sync failed`;
  } finally {
    if (token === planToken) {
      state.planning = false;
      if (ui.planStatus.textContent === "synchronizing plan…") {
        ui.planStatus.textContent = state.draft ? `${SCHEMA_MARKER} · sync failed` : SCHEMA_MARKER;
      }
      renderCurrentPlan();
    }
  }
}

function handleEvaluateResult(result) {
  if (!result || typeof result !== "object") {
    showEvalError("Plan returned an unexpected response.");
    return;
  }
  renderWarnings(result.warnings);

  if (!result.ok) {
    showEvalError(result.error || "Plan failed.", result.traceback);
    return;
  }
  if (!result.plan) {
    showEvalError("Plan succeeded but returned no plan.");
    return;
  }

  hideEvalError();
  if (result.flow_name && result.flow_name !== state.flowName) {
    state.flowName = result.flow_name;
    syncNodeSelection();
  }
  const wanted = state.selectedKey || nodeKey(result.plan.root);
  const synchronized = result.plan_synchronized === true;
  state.inspection = new Map();
  applyPlan(result.plan, {
    synchronized,
    selectedKey: wanted,
    status: synchronized ? `${SCHEMA_MARKER} · synchronized` : "saved exploration · unvalidated",
  });
}

function resolveNodeByKey(key) {
  selectNode(key);
  resolveSelectedNode();
}

async function resolveSelectedNode() {
  if (!state.flowFile) {
    showEvalError("Select a .py flow file first.");
    return;
  }
  if (!state.plan) {
    showEvalError("Select a flow before resolving.");
    return;
  }
  if (state.draft || state.planning) {
    showEvalError("Wait for the current plan synchronization before resolving.");
    return;
  }
  const selectionError = flowSelectionError();
  if (selectionError) {
    showEvalError(selectionError);
    return;
  }
  const node = selectedPlanNode();
  if (!node) {
    showEvalError("Select a node in the graph to resolve.");
    return;
  }
  if (state.resolving) return;
  hideEvalError();
  const token = planToken;
  const inspectionKey = nodeKey(node);
  markAllInspectionStale();
  state.inspection.set(inspectionKey, {
    name: node.name,
    path: Array.isArray(node.path) ? node.path : [],
    instance: node.instance ?? 1,
    provisional: false,
    resolving: true,
    stale: false,
    value: null,
  });
  state.resolving = true;
  ui.planStatus.textContent = `${SCHEMA_MARKER} · resolving occurrence`;
  renderCurrentPlan();
  try {
    const result = await postJson("/api/resolve", {
      ...buildPayload(),
      target: {
        name: node.name,
        path: Array.isArray(node.path) ? node.path : [],
        instance: node.instance ?? 1,
      },
    });
    if (token !== planToken) return;
    handleResolveResult(result);
  } catch (error) {
    if (token !== planToken) return;
    showEvalError(`Resolve failed: ${error.message}`);
  } finally {
    if (token === planToken) {
      state.resolving = false;
      const current = state.inspection.get(inspectionKey);
      if (current?.resolving === true) {
        state.inspection.set(inspectionKey, {
          ...current,
          provisional: false,
          resolving: false,
          stale: true,
        });
        ui.planStatus.textContent = `${SCHEMA_MARKER} · resolution failed`;
      }
      renderCurrentPlan();
    }
  }
}

function handleResolveResult(result) {
  if (!result || typeof result !== "object") {
    showEvalError("Resolve returned an unexpected response.");
    return;
  }
  renderWarnings(result.warnings);

  if (!result.ok) {
    showEvalError(result.error || "Resolve failed.", result.traceback);
    return;
  }
  if (!result.plan) {
    showEvalError("Resolve succeeded but returned no plan.");
    return;
  }

  hideEvalError();
  if (result.flow_name && result.flow_name !== state.flowName) {
    state.flowName = result.flow_name;
    syncNodeSelection();
  }
  state.inspection = indexResolved(result.resolved);
  applyPlan(result.plan, {
    synchronized: true,
    selectedKey: state.selectedKey || nodeKey(result.plan.root),
    status: "flow-plan/4 · synchronized",
  });
}

function selectNode(key) {
  state.selectedKey = key;
  selectGraphNode(ui.graph, key);
  renderNodeEditor();
  syncControls();
}

// -------------------------------------------------------- parameter editor ----

function widgetKind(type) {
  const text = String(type || "").toLowerCase();
  if (text.includes("list") || text.includes("dict") || text.includes("tuple") || text.includes("set")) {
    return "json";
  }
  if (text.includes("bool")) return "bool";
  if (text.includes("float") || text.includes("decimal")) return "float";
  if (text.includes("int")) return "int";
  return "text";
}

// Numeric coercion shared by the parameter and policy fields.
function toNumber(text, integer) {
  const value = Number(text);
  if (!Number.isFinite(value)) return null;
  if (integer && !Number.isSafeInteger(value)) return null;
  return value;
}

function buildParam(param, commit) {
  const display = paramDisplay(param);
  const editable = display.editable;
  const note = display.note;
  const kind = widgetKind(param.type);
  const value = param.value;

  const row = document.createElement("div");
  row.className = `param${editable ? "" : " readonly"}`;
  if (!editable && note) row.title = note;

  const inputId = nextId("param");
  const head = document.createElement("label");
  head.className = "param-head";
  head.htmlFor = inputId;
  const name = document.createElement("span");
  name.className = "param-name";
  name.textContent = param.name;
  const type = document.createElement("span");
  type.className = "param-type";
  type.textContent = param.type || "value";
  head.append(name, type);
  if (param.required) {
    const required = document.createElement("span");
    required.className = "param-required";
    required.textContent = "required";
    head.append(required);
  }
  row.append(head);

  let input;
  let error = null;

  const setError = (text) => {
    if (!error) return;
    error.textContent = text || "";
    error.classList.toggle("hidden", !text);
  };

  if (kind === "bool") {
    input = document.createElement("input");
    input.type = "checkbox";
    input.id = inputId;
    input.checked = Boolean(value);
    input.disabled = !editable;
    input.addEventListener("change", () => {
      commit(input.checked);
    });
  } else if (kind === "int" || kind === "float") {
    input = document.createElement("input");
    input.type = "number";
    input.id = inputId;
    input.step = kind === "int" ? "1" : "any";
    input.value = value === null || value === undefined ? "" : String(value);
    input.disabled = !editable;
    input.addEventListener("input", () => {
      const text = input.value.trim();
      if (text === "") {
        setError("enter a number");
        return;
      }
      const number = toNumber(text, kind === "int");
      if (number === null) {
        setError(kind === "int" ? "not an integer" : "not a number");
        return;
      }
      setError(null);
      commit(number);
    });
  } else if (kind === "json") {
    input = document.createElement("textarea");
    input.id = inputId;
    input.spellcheck = false;
    input.rows = 3;
    input.value = JSON.stringify(value ?? null, null, 2);
    input.disabled = !editable;
    input.addEventListener("input", () => {
      try {
        const parsed = JSON.parse(input.value);
        setError(null);
        commit(parsed);
      } catch (parseError) {
        setError(`invalid JSON: ${parseError.message}`);
      }
    });
  } else {
    input = document.createElement("input");
    input.type = "text";
    input.id = inputId;
    input.value = value === null || value === undefined ? "" : String(value);
    input.disabled = !editable;
    input.addEventListener("input", () => {
      commit(input.value);
    });
  }

  if (!editable) {
    input.title = note || "read-only";
    row.title = note || "read-only";
  }
  row.append(input);

  if (!editable && note) {
    const noteNode = document.createElement("div");
    noteNode.className = "muted";
    noteNode.textContent = note;
    row.append(noteNode);
  }

  if (editable) {
    error = document.createElement("div");
    error.className = "field-error hidden";
    error.setAttribute("role", "alert");
    row.append(error);
  }

  return row;
}

// A v4 Path is tagged; its display string never replaces the tag itself.
function pathValue(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  return value.$flow === "path" && typeof value.value === "string" ? value.value : null;
}

function displayParamValue(value, type) {
  if (
    value?.$flow === "float" ||
    (value?.$flow === "int" && typeof value.value === "string")
  ) {
    return value.value;
  }
  if (String(type || "").toLowerCase().includes("path")) {
    const path = pathValue(value);
    if (path !== null) return path;
  }
  return value;
}

function setPolicyValue(node, key, value) {
  node.policy = { ...(node.policy || {}), [key]: value };
}

function formatResolvedValue(value) {
  if (value === undefined) return "undefined";
  if (value === null) return "null";
  if (typeof value === "string") return value;
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}

function buildInspectionDetails(inspection) {
  const status = inspectionStatus(inspection);
  if (!status) return null;
  const block = document.createElement("div");
  block.className = "resolved-value";
  block.dataset.inspectionState = status;
  const heading = document.createElement("h3");
  heading.textContent = {
    resolved: "Provisional resolved value",
    unresolved: "Unresolved occurrence",
    resolving: "Resolving occurrence",
    stale: "Stale resolution",
  }[status];
  block.append(heading);
  if (status === "resolved") {
    const pre = document.createElement("pre");
    pre.textContent = formatResolvedValue(inspection.value);
    block.append(pre);
  } else {
    const note = document.createElement("p");
    note.className = "muted";
    note.textContent = {
      unresolved: "No provisional value is available for this occurrence.",
      resolving: "Resolution is running; the current plan remains visible.",
      stale: "Local edits invalidated this resolution. Resolve again for a current value.",
    }[status];
    block.append(note);
  }
  return block;
}

function buildAutoResolveToggle(node) {
  const label = document.createElement("label");
  label.className = "auto-resolve";
  const input = document.createElement("input");
  input.type = "checkbox";
  input.id = nextId("auto-resolve");
  input.checked = node.auto_resolve === true;
  input.addEventListener("change", () => {
    node.auto_resolve = input.checked;
    upsertOverride(state.plan, node, { auto_resolve: input.checked });
    state.planSynchronized = false;
    staleInspectionForKey(nodeKey(node));
    scheduleEvaluate();
  });
  const text = document.createElement("span");
  text.textContent = "auto_resolve";
  const note = document.createElement("span");
  note.className = "muted";
  note.textContent = "eligible for automatic exploration";
  label.htmlFor = input.id;
  label.append(input, text, note);
  return label;
}

function renderNodeEditor() {
  ui.nodeEditor.replaceChildren();
  syncResolveButton();
  if (!state.plan) {
    if (!state.rootInputs) {
      ui.selectedNode.textContent = "none";
      ui.nodeEditor.append(message("Select a node in the graph.", "muted"));
      return;
    }
    ui.selectedNode.textContent = state.flowName || "root";
    for (const param of state.rootInputs) {
      ui.nodeEditor.append(
        buildParam({ ...param, value: displayParamValue(param.value, param.type) }, (value) => {
          param.value = editedParamValue(param, value);
          scheduleEvaluate();
        }),
      );
    }
    return;
  }
  const node = selectedPlanNode();
  if (!node) {
    ui.selectedNode.textContent = "none";
    ui.nodeEditor.append(message("Select a node in the graph.", "muted"));
    return;
  }

  ui.selectedNode.textContent = `${node.name} #${node.instance}`;
  ui.nodeEditor.append(buildAutoResolveToggle(node));

  const inspection = state.inspection.get(nodeKey(node));
  const inspectionDetails = buildInspectionDetails(inspection);
  if (inspectionDetails) ui.nodeEditor.append(inspectionDetails);

  const params = occurrenceParams(state.plan, node);
  if (!params.length) {
    ui.nodeEditor.append(message("No parameters on this occurrence.", "muted"));
  } else {
    for (const param of params) {
      ui.nodeEditor.append(
        buildParam({ ...param, value: displayParamValue(param.value, param.type) }, (value) => {
          param.value = editedParamValue(param, value);
          staleInspectionForKey(nodeKey(node));
          if (Number(node.id) === 0) scheduleEvaluate();
          else {
            upsertOverride(state.plan, node, {
              params: [{ name: param.name, value: param.value }],
            });
            invalidatePendingWorkForNodeEdit();
          }
        }),
      );
    }
  }
  ui.nodeEditor.append(buildPolicyEditor(node));
}

function parsePolicyField(value, field) {
  if (field.type === "boolean") {
    return { value: Boolean(value) };
  }
  const kind = field.type === "integer" ? "int" : "float";
  const allowEmpty = Boolean(field.nullable);
  const text = String(value ?? "");
  if (text.trim() === "") {
    return allowEmpty ? { value: null } : { error: "enter a number" };
  }
  const number = toNumber(text, kind === "int");
  if (number === null) {
    return { error: kind === "int" ? "not an integer" : "not a number" };
  }
  if (field.minimum !== null && field.minimum !== undefined && number < field.minimum) {
    return { error: `not a ${field.minimum <= 0 ? "non-negative" : "value >= " + field.minimum} ${kind === "int" ? "integer" : "number"}` };
  }
  if (
    field.exclusiveMinimum !== null &&
    field.exclusiveMinimum !== undefined &&
    number <= field.exclusiveMinimum
  ) {
    return { error: `must be > ${field.exclusiveMinimum}` };
  }
  return { value: number };
}

function buildPolicyEditor(node) {
  const box = document.createElement("div");
  box.className = "policy";
  const heading = document.createElement("h3");
  heading.textContent = `Policy — ${node.name}`;
  box.append(heading);

  const grid = document.createElement("div");
  grid.className = "policy-grid";
  const policy = node.policy || {};
  const fields = Array.isArray(state.schema?.policy) ? state.schema.policy : [];
  if (!fields.length) {
    box.append(message("Policy schema is unavailable.", "muted"));
    return box;
  }

  for (const field of fields) {
    const key = field.name;
    const booleanField = field.type === "boolean";
    const kind = field.type === "integer" ? "int" : "float";
    const label = document.createElement("label");
    const inputId = nextId("policy");
    label.htmlFor = inputId;
    label.textContent = key;
    const input = document.createElement("input");
    input.id = inputId;

    const error = document.createElement("div");
    error.className = "field-error hidden";
    error.setAttribute("role", "alert");

    if (booleanField) {
      input.type = "checkbox";
      input.checked = policy[key] === true;
      input.addEventListener("change", () => {
        const parsed = parsePolicyField(input.checked, field);
        error.classList.add("hidden");
        setPolicyValue(node, key, parsed.value);
        upsertOverride(state.plan, node, { policy: { [key]: parsed.value } });
        staleInspectionForKey(nodeKey(node));
        invalidatePendingWorkForNodeEdit();
      });
    } else {
      input.type = "number";
      input.step = kind === "int" ? "1" : "any";
      if (field.minimum !== null && field.minimum !== undefined) {
        input.min = String(field.minimum);
      }
      input.placeholder = field.nullable ? "none" : String(field.minimum ?? 0);
      input.value =
        policy[key] === null || policy[key] === undefined ? "" : String(policy[key]);

      input.addEventListener("input", () => {
        const parsed = parsePolicyField(input.value, field);
        if (parsed.error) {
          error.textContent = parsed.error;
          error.classList.remove("hidden");
          return;
        }
        error.classList.add("hidden");
        setPolicyValue(node, key, parsed.value);
        upsertOverride(state.plan, node, { policy: { [key]: parsed.value } });
        staleInspectionForKey(nodeKey(node));
        invalidatePendingWorkForNodeEdit();
      });
    }

    const cell = document.createElement("div");
    cell.className = "policy-cell";
    cell.append(input, error);
    grid.append(label, cell);
  }

  box.append(grid);
  return box;
}

// --------------------------------------------------------------- messages ----

function showEvalError(messageText, traceback) {
  ui.evalError.replaceChildren();
  const headline = document.createElement("div");
  headline.textContent = messageText;
  ui.evalError.append(headline);
  if (traceback) {
    const details = document.createElement("details");
    details.className = "details";
    const summary = document.createElement("summary");
    summary.textContent = "traceback";
    const pre = document.createElement("pre");
    pre.textContent = traceback;
    details.append(summary, pre);
    ui.evalError.append(details);
  }
  ui.evalError.classList.remove("hidden");
}

function hideEvalError() {
  ui.evalError.classList.add("hidden");
  ui.evalError.replaceChildren();
}

function renderWarnings(warnings) {
  ui.warnings.replaceChildren();
  const list = Array.isArray(warnings) ? warnings : [];
  if (!list.length) {
    ui.warnings.classList.add("hidden");
    return;
  }
  for (const warning of list) {
    const item = document.createElement("li");
    item.textContent = String(warning);
    ui.warnings.append(item);
  }
  ui.warnings.classList.remove("hidden");
}

// ----------------------------------------------------------------- run view ----

function setHistoryMessage(text) {
  const option = document.createElement("option");
  option.value = "";
  option.textContent = text;
  ui.runHistory.replaceChildren(option);
  ui.runHistory.disabled = true;
}

async function refreshJobHistory() {
  const token = ++historyToken;
  try {
    const runs = await api("/api/jobs");
    if (token !== historyToken) return;
    const entries = Array.isArray(runs) ? runs : [];
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = entries.length ? "Select previous run" : "No finished runs";
    ui.runHistory.replaceChildren(placeholder);
    for (const run of entries) {
      const option = document.createElement("option");
      option.value = String(run.id);
      const identity = run.run_id || String(run.id).slice(0, 8);
      option.textContent = `${run.created} · ${run.flow_name || "flow"} · ${identity} · ${run.state}`;
      option.title = run.log_path || "Run log path unavailable";
      ui.runHistory.append(option);
    }
    if (entries.some((run) => run.id === state.viewedJobId)) {
      ui.runHistory.value = state.viewedJobId;
    }
    ui.runHistory.disabled = !entries.length || Boolean(state.jobId);
  } catch (error) {
    if (token !== historyToken) return;
    setHistoryMessage("Run history unavailable");
    ui.runHistory.title = error.message;
  }
}

function setRunIdentity(status, jobId) {
  const result = status?.result || null;
  const run = result?.run || null;
  const parts = [
    jobId ? `job ${jobId}` : null,
    result?.flow_name ? `flow ${result.flow_name}` : null,
    run?.run_id ? `run ${run.run_id}` : null,
    run?.log ? `log ${run.log}` : status?.log_dir ? `log directory ${status.log_dir}` : null,
  ];
  const text = parts.filter(Boolean).join(" · ");
  ui.runIdentity.textContent = text;
  ui.runIdentity.title = run?.log || status?.log_dir || "";
}

async function viewRun(jobId) {
  if (!jobId || state.jobId) return;
  const token = ++runViewToken;
  if (state.source) {
    state.source.close();
    state.source = null;
  }
  state.viewedJobId = jobId;
  state.run = null;
  setGraphNodeStates(ui.graph, new Map());
  ui.log.replaceChildren();
  ui.resultBanner.classList.add("hidden");
  ui.resultBanner.replaceChildren();
  setJobStatus("loading…");
  setRunIdentity(null, jobId);
  try {
    const status = await api(`/api/jobs/${encodeURIComponent(jobId)}`);
    if (token !== runViewToken) return;
    setJobStatus(status?.state || "done");
    setRunIdentity(status, jobId);
    showResult(status?.result, status?.state, status?.error, jobId);
    openStream(jobId, true);
    syncControls();
  } catch (error) {
    if (token !== runViewToken) return;
    setJobStatus("cannot load run");
    showEvalError(`Cannot load run ${jobId}: ${error.message}`);
  }
}

function startRunGraph() {
  state.run = buildRunState(state.plan);
  state.runRecords = [];
  refreshRunGraph();
}

function applyRunRecord(record) {
  if (!state.run) return;
  state.runRecords.push(record);
  if (applyRunStateRecord(state.run, record)) refreshRunGraph();
}

function refreshRunGraph() {
  if (!state.run) return;
  setGraphNodeStates(ui.graph, computeRunStates(state.run));
}

function finishRunGraph(plan = null) {
  const run = plan ? buildRunState(plan) : state.run;
  if (!run) return;
  if (plan) {
    for (const record of state.runRecords) applyRunStateRecord(run, record);
  }
  setGraphNodeStates(ui.graph, new Map(run.outcomes));
  state.run = null;
  state.runRecords = [];
}

// ----------------------------------------------------------------- execute ----

async function execute() {
  if (!state.flowFile) {
    showEvalError("Select a .py flow file first.");
    return;
  }
  if (!state.plan || state.draft || state.planning) {
    showEvalError("Wait for the current plan synchronization before executing.");
    return;
  }
  const selectionError = flowSelectionError();
  if (selectionError) {
    showEvalError(selectionError);
    return;
  }
  hideEvalError();
  runViewToken += 1;
  state.viewedJobId = null;
  ui.runHistory.value = "";
  ui.runHistory.disabled = true;
  setRunIdentity(null, null);
  ui.execute.disabled = true;
  ui.cancel.disabled = false;
  ui.cancel.classList.remove("hidden");
  ui.resultBanner.classList.add("hidden");
  ui.resultBanner.replaceChildren();
  ui.log.replaceChildren();
  setJobStatus("starting…");
  lockRootForRun();
  startRunGraph();

  try {
    const data = await postJson("/api/execute", buildPayload());
    if (!data?.job_id) throw new Error("response did not include a job_id");
    state.jobId = data.job_id;
    setRunIdentity(null, data.job_id);
    openStream(data.job_id);
  } catch (error) {
    setJobStatus("failed to start");
    showEvalError(`Execute failed: ${error.message}`);
    ui.cancel.classList.add("hidden");
    state.jobId = null;
    finishRunGraph();
    syncControls();
    unlockRootAfterRun();
  }
}

function openStream(jobId, replay = false) {
  if (state.source) {
    state.source.close();
    state.source = null;
  }
  const source = new EventSource(`/api/jobs/${encodeURIComponent(jobId)}/events`);
  state.source = source;

  source.addEventListener("status", (event) => {
    if (state.source !== source) return;
    const data = parseEvent(event);
    setJobStatus(data?.state || "status");
  });
  source.addEventListener("log", (event) => {
    if (state.source !== source) return;
    const data = parseEvent(event);
    const record = data?.record ?? data;
    if (!replay) applyRunRecord(record);
    appendLog(record);
  });
  source.addEventListener("done", (event) => {
    source.close();
    if (state.source !== source) return;
    const data = parseEvent(event);
    state.source = null;
    if (!replay) state.jobId = null;
    finishRun(data, jobId, replay);
  });
  source.onerror = () => {
    if (state.source === source) setJobStatus("stream disconnected — retrying");
  };
}

function parseEvent(event) {
  try {
    return JSON.parse(event.data);
  } catch {
    return { text: event.data };
  }
}

function finishRun(data, jobId, replay = false) {
  setJobStatus(data?.state || "done");
  state.viewedJobId = jobId;
  const completedPlan = replay ? null : data?.result?.plan || null;
  if (completedPlan) {
    if (data.result.flow_name && data.result.flow_name !== state.flowName) {
      state.flowName = data.result.flow_name;
      syncNodeSelection();
    }
    const synchronized = data.result.plan_synchronized === true;
    const status = synchronized
      ? `${SCHEMA_MARKER} · synchronized`
      : state.planSynchronized
        ? "edited · unvalidated"
        : "saved exploration · unvalidated";
    markAllInspectionStale();
    applyPlan(completedPlan, {
      synchronized,
      selectedKey: state.selectedKey || nodeKey(completedPlan.root),
      status,
    });
  }
  finishRunGraph(completedPlan);
  setRunIdentity({ result: data?.result }, jobId);
  showResult(data?.result, data?.state, data?.error, jobId);
  if (data?.result && Array.isArray(data.result.warnings)) {
    renderWarnings(data.result.warnings);
  }
  ui.cancel.classList.add("hidden");
  ui.cancel.disabled = false;
  syncControls();
  unlockRootAfterRun();
  void refreshJobHistory();
}

function setJobStatus(text) {
  ui.jobStatus.textContent = String(text);
}

function logSummary(record) {
  if (record === null || record === undefined) return "log";
  if (typeof record !== "object") return String(record);
  const node = record.node ?? record.name ?? record.flow ?? "?";
  const status = record.status ?? record.event ?? record.state ?? record.level ?? "log";
  const duration = record.duration_ms ?? record.durationMs ?? record.elapsed_ms;
  const attempt = record.attempt != null ? ` #${record.attempt}` : "";
  const timing =
    duration === null || duration === undefined || Number.isNaN(Number(duration))
      ? ""
      : ` · ${Number(duration)} ms`;
  return `${node}${attempt} · ${status}${timing}`;
}

function appendLog(record) {
  const item = document.createElement("li");
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = logSummary(record);
  const body = document.createElement("pre");
  body.textContent = JSON.stringify(record ?? null, null, 2);
  details.append(summary, body);
  item.append(details);

  const nearBottom = ui.log.scrollHeight - ui.log.scrollTop - ui.log.clientHeight < 48;
  ui.log.append(item);
  if (nearBottom) ui.log.scrollTop = ui.log.scrollHeight;
}

function showResult(result, finalState, topError, jobId = null) {
  const banner = ui.resultBanner;
  banner.replaceChildren();
  banner.classList.remove("hidden", "bad");

  const run = result?.run || null;
  const failed =
    finalState !== "succeeded" ||
    result?.ok === false ||
    Boolean(topError) ||
    Boolean(result?.error);
  if (failed) banner.classList.add("bad");

  const parts = [
    ["execution status", run?.status ?? finalState ?? "unknown"],
    ["returned result", run?.result ?? null],
    ["duration", run?.duration_ms != null ? `${run.duration_ms} ms` : result?.duration_ms != null ? `${result.duration_ms} ms` : null],
    ["node", run?.node || null],
    ["attempt", run?.attempt != null ? String(run.attempt) : null],
    ["error", run?.error ?? result?.error ?? topError ?? null],
    [
      "failed nodes",
      Array.isArray(run?.failed_nodes) && run.failed_nodes.length
        ? run.failed_nodes.map((path) => (Array.isArray(path) ? path.join(" › ") : String(path))).join("; ")
        : null,
    ],
    ["log path", run?.log || null],
    ["run id", run?.run_id || null],
    ["job id", jobId],
  ];

  let shown = 0;
  for (const [key, value] of parts) {
    if (value === null || value === undefined || value === "") continue;
    const keyNode = document.createElement("span");
    keyNode.className = "key";
    keyNode.textContent = `${key}:`;
    const valueNode = document.createElement("span");
    valueNode.className = "val";
    const text = typeof value === "object" ? JSON.stringify(value) : String(value);
    valueNode.textContent = text.length > 600 ? `${text.slice(0, 597)}…` : text;
    valueNode.title = text;
    banner.append(keyNode, valueNode);
    if (key === "log path") {
      const open = document.createElement("button");
      open.type = "button";
      open.className = "small";
      open.textContent = "Open log";
      open.addEventListener("click", () => openArtifact(String(value)));
      banner.append(open);
    }
    shown += 1;
  }
  if (!shown) {
    const plain = document.createElement("span");
    plain.textContent = finalState || "done";
    banner.append(plain);
  }
}

async function cancelRun() {
  if (!state.jobId) return;
  ui.cancel.disabled = true;
  try {
    const status = await api(`/api/jobs/${encodeURIComponent(state.jobId)}/cancel`, {
      method: "POST",
    });
    setJobStatus(status?.state || "cancelling…");
  } catch (error) {
    if (error.status === 404) {
      // The job is gone (server restarted or the record was already dropped).
      if (state.source) {
        state.source.close();
        state.source = null;
      }
      state.jobId = null;
      ui.cancel.classList.add("hidden");
      setJobStatus("job already finished");
      syncControls();
      unlockRootAfterRun();
    } else {
      setJobStatus("cancel failed");
      showEvalError(`Cancel failed: ${error.message}`);
    }
  } finally {
    ui.cancel.disabled = false;
  }
}

// ----------------------------------------------------------------- wiring ----

ui.fileList.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-path]");
  if (!button) return;
  const path = button.dataset.path;
  if (button.dataset.kind === "dir") {
    toggleDir(path).catch((error) =>
      showEvalError(`Cannot list ${path}: ${error.message}`),
    );
  } else {
    selectFile(path).catch((error) =>
      showEvalError(`Cannot open ${path}: ${error.message}`),
    );
  }
});

ui.openRoot.addEventListener("click", switchRoot);
ui.projectRoot.addEventListener("input", syncRootButton);
ui.projectRoot.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    switchRoot();
  }
});
ui.resolveNode.addEventListener("click", resolveSelectedNode);
ui.execute.addEventListener("click", execute);
ui.cancel.addEventListener("click", cancelRun);
ui.fitGraph.addEventListener("click", () => fitGraph(ui.graph));
ui.clearLog.addEventListener("click", () => {
  ui.log.replaceChildren();
  ui.runHistory.value = "";
});
ui.runHistory.addEventListener("change", () => viewRun(ui.runHistory.value));
ui.closeFileViewer.addEventListener("click", () => ui.fileViewer.close());
ui.fileViewer.addEventListener("close", () => {
  state.viewedFile = null;
});
ui.importViewedPlan.addEventListener("click", () => {
  const viewed = state.viewedFile;
  if (!viewed || viewed.token !== artifactToken) return;
  ui.fileViewer.close();
  importPlanText(viewed.content, viewed.path, viewed.token).catch((error) =>
    showEvalError(`Cannot import ${viewed.path}: ${error.message}`),
  );
});
ui.importPlan.addEventListener("click", () => ui.planFile.click());
ui.exportPlan.addEventListener("click", exportPlan);

ui.planFile.addEventListener("change", () => {
  const file = ui.planFile.files?.[0];
  ui.planFile.value = "";
  if (!file) return;
  file
    .text()
    .then((text) => importPlanText(text, file.name))
    .catch((error) => showEvalError(`Cannot read ${file.name}: ${error.message}`));
});

renderNodeCards("Select a .py file to list nodes.");

boot().catch((error) => {
  ui.health.textContent = `startup failed: ${error.message}`;
  ui.health.classList.add("bad");
});
