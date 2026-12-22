// Self-contained SVG layered DAG renderer. No dependencies, no innerHTML.
//
// Orientation: an edge is `from` -> `to`, where `from` is the dependency
// (producer) and `to` is the dependent (consumer), matching flow-plan/3. A
// node's layer is the longest dependency chain above it, so a node with no
// dependencies is at layer 0. Layers are drawn top-to-bottom: dependencies
// (sources of data) above, dependents below. Arrows are drawn dependency ->
// dependent, i.e. downward data flow.

import { nodeKey } from "./plan.js";

const NS = "http://www.w3.org/2000/svg";
export const ROOT_NODE_ID = "root";
const NODE_W = 212;
const NODE_H = 96;
const COL_GAP = 36;
const ROW_GAP = 58;
const stateBySvg = new WeakMap();
let markerSeq = 0;

function el(name, attrs = {}) {
  const node = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attrs)) {
    if (value !== undefined && value !== null) node.setAttribute(key, String(value));
  }
  return node;
}

function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

function short(value, limit) {
  let text;
  if (value === null || value === undefined) {
    text = String(value);
  } else if (typeof value === "object") {
    try {
      text = JSON.stringify(value);
    } catch {
      text = String(value);
    }
  } else {
    text = String(value);
  }
  return text.length > limit ? `${text.slice(0, limit - 1)}…` : text;
}

function edgeEnds(edge) {
  return { from: edge.from ?? edge.source, to: edge.to ?? edge.target };
}

function clip(value, limit) {
  const text = String(value ?? "");
  return text.length > limit ? `${text.slice(0, limit - 1)}…` : text;
}

// View-only plan: append the synthetic root (the selected flow's parameters)
// and branch it to every entry node (a node that is never a dependent).
export function withRootNode(plan, label) {
  const nodes = Array.isArray(plan?.nodes) ? plan.nodes : [];
  const edges = Array.isArray(plan?.edges) ? plan.edges : [];

  const dependents = new Set();
  for (const edge of edges) {
    const { to } = edgeEnds(edge);
    if (to !== undefined) dependents.add(String(to));
  }
  const rootEdges = [];
  for (const node of nodes) {
    if (!dependents.has(String(node.id))) rootEdges.push({ from: ROOT_NODE_ID, to: node.id });
  }

  const rootNode = {
    id: ROOT_NODE_ID,
    name: label || "Flow parameters",
    kind: "root",
    instance: 1,
    params: plan?.parameters || [],
  };
  return {
    ...plan,
    nodes: [...nodes, rootNode],
    edges: [...edges, ...rootEdges],
  };
}

export function inspectionStatus(info) {
  if (!info) return null;
  if (info.resolving === true) return "resolving";
  if (info.stale === true) return "stale";
  if (info.provisional === true) return "resolved";
  return "unresolved";
}

// Pure graph view: synthetic root, stable node keys, and inspection markers
// kept out of the engine plan document.
export function buildGraphView(plan, options = {}) {
  if (!plan) return null;
  const base = withRootNode(plan, options.label);
  const inspection = options.inspection instanceof Map ? options.inspection : new Map();
  return {
    ...base,
    nodes: base.nodes.map((node) => {
      const isRoot = node.kind === "root";
      const key = isRoot ? ROOT_NODE_ID : nodeKey(node);
      const info = isRoot ? null : inspection.get(key);
      const inspectionState = info
        ? inspectionStatus(info)
        : !isRoot && inspection.size > 0
          ? "unresolved"
          : null;
      return {
        ...node,
        key,
        inspectionState,
        provisional: inspectionState === "resolved",
      };
    }),
  };
}

export function computeLayout(plan) {
  const nodes = Array.isArray(plan?.nodes) ? plan.nodes : [];
  const edges = Array.isArray(plan?.edges) ? plan.edges : [];

  const byId = new Map();
  for (const node of nodes) byId.set(String(node.id), node);

  const deps = new Map();
  for (const node of nodes) deps.set(String(node.id), []);
  const links = [];
  for (const edge of edges) {
    const { from, to } = edgeEnds(edge);
    if (from === undefined || to === undefined) continue;
    const source = String(from);
    const target = String(to);
    if (!byId.has(source) || !byId.has(target)) continue;
    deps.get(target).push(source);
    links.push({ source, target });
  }

  const memo = new Map();
  const visiting = new Set();
  function rank(id) {
    if (memo.has(id)) return memo.get(id);
    if (visiting.has(id)) return 0; // defensive: plans should be acyclic
    visiting.add(id);
    let best = 0;
    for (const dep of deps.get(id) || []) best = Math.max(best, 1 + rank(dep));
    visiting.delete(id);
    memo.set(id, best);
    return best;
  }

  const ranks = new Map();
  let maxRank = 0;
  for (const node of nodes) {
    const value = rank(String(node.id));
    ranks.set(String(node.id), value);
    maxRank = Math.max(maxRank, value);
  }

  const rows = new Map();
  for (const node of nodes) {
    const value = ranks.get(String(node.id));
    if (!rows.has(value)) rows.set(value, []);
    rows.get(value).push(node);
  }
  for (const row of rows.values()) {
    row.sort((a, b) => String(a.id).localeCompare(String(b.id), undefined, { numeric: true }));
  }

  const widest = rows.size ? Math.max(...[...rows.values()].map((row) => row.length)) : 0;
  const width = widest * NODE_W + Math.max(0, widest - 1) * COL_GAP;
  const height = nodes.length ? (maxRank + 1) * NODE_H + maxRank * ROW_GAP : 0;

  const positions = new Map();
  for (const [layer, row] of rows) {
    const rowWidth = row.length * NODE_W + (row.length - 1) * COL_GAP;
    const startX = (width - rowWidth) / 2;
    const y = layer * (NODE_H + ROW_GAP);
    row.forEach((node, index) => {
      positions.set(String(node.id), { x: startX + index * (NODE_W + COL_GAP), y });
    });
  }

  return { nodes, links, positions, width, height };
}

export function renderGraph(svg, plan, options = {}) {
  const previous = stateBySvg.get(svg);
  if (previous?.dispose) previous.dispose();
  clear(svg);
  svg.classList.remove("panning");

  const view = buildGraphView(plan, {
    label: options.rootLabel,
    inspection: options.inspection,
  });
  const { nodes, links, positions, width, height } = computeLayout(view);
  const state = { transform: null, width, height, dispose: null, fit: null };
  stateBySvg.set(svg, state);

  if (nodes.length === 0) {
    const note = el("text", { class: "graph-note", x: 28, y: 46 });
    note.textContent = options.emptyText || "No nodes — this flow has a plain root.";
    svg.append(note);
    return;
  }

  markerSeq += 1;
  const markerId = `graph-arrow-${markerSeq}`;
  const defs = el("defs");
  const marker = el("marker", {
    id: markerId,
    markerWidth: 8,
    markerHeight: 8,
    refX: 7,
    refY: 3,
    orient: "auto",
  });
  marker.append(el("path", { class: "edge-arrow", d: "M0,0 L7,3 L0,6 Z" }));
  defs.append(marker);
  svg.append(defs);

  const viewport = el("g", { class: "viewport" });
  svg.append(viewport);
  const transform = { k: 1, x: 0, y: 0 };
  state.transform = transform;

  function applyTransform() {
    viewport.setAttribute(
      "transform",
      `translate(${transform.x} ${transform.y}) scale(${transform.k})`,
    );
  }

  for (const { source, target } of links) {
    // Draw dependency -> dependent so the arrow follows the data flow downward.
    const sourcePos = positions.get(source);
    const targetPos = positions.get(target);
    if (!sourcePos || !targetPos) continue;
    const x1 = sourcePos.x + NODE_W / 2;
    const y1 = sourcePos.y + NODE_H;
    const x2 = targetPos.x + NODE_W / 2;
    const y2 = targetPos.y - 2;
    const midY = (y1 + y2) / 2;
    const path = el("path", {
      class: "edge",
      d: `M${x1},${y1} C${x1},${midY} ${x2},${midY} ${x2},${y2}`,
      "marker-end": `url(#${markerId})`,
    });
    viewport.append(path);
  }

  const selected = options.selectedKey === undefined || options.selectedKey === null
    ? null
    : String(options.selectedKey);

  for (const node of nodes) {
    const pos = positions.get(String(node.id));
    if (!pos) continue;
    const nodeId = String(node.id);
    const key = String(node.key ?? nodeId);
    const name = String(node.name ?? nodeId);
    const kind = String(node.kind ?? "node");
    const instance = node.instance ?? 1;
    const isRoot = kind === "root";
    const inspectionState = isRoot ? null : node.inspectionState;
    const provisional = inspectionState === "resolved";
    const inspectionLabel = {
      resolved: "provisional",
      unresolved: "unresolved",
      resolving: "resolving",
      stale: "stale",
    }[inspectionState];
    const inspectionSuffix = inspectionLabel ? ` · ${inspectionLabel}` : "";
    const params = (node.params || []).map((param) => {
      return `${param.name}=${short(param.value ?? param.default, 14)}`;
    });
    const paramText = params.length ? clip(params.join(", "), 34) : "no parameters";
    const fullParams = params.length ? params.join(", ") : "no parameters";

    const group = el("g", {
      class: `graph-node${isRoot ? " root" : ""}${provisional ? " provisional" : ""}${inspectionState ? ` ${inspectionState}` : ""}${key === selected ? " selected" : ""}`,
      transform: `translate(${pos.x} ${pos.y})`,
      "data-node-id": nodeId,
      "data-node-key": key,
      tabindex: "0",
      role: "button",
      "aria-label": isRoot
        ? `${name}, instance ${instance}, root. Select to edit flow parameters.`
        : `${name}, instance ${instance}, ${kind}. Select to edit parameters; double-click to resolve.`,
    });
    group.append(el("rect", { class: "node-box", width: NODE_W, height: NODE_H, rx: 8, ry: 8 }));

    const nameText = el("text", { class: "node-name", x: 12, y: 24 });
    nameText.textContent = clip(name, 24);
    group.append(nameText);

    const meta = el("text", { class: "node-meta", x: 12, y: 42 });
    meta.textContent = isRoot
      ? `root · ${params.length} inputs`
      : `#${instance} · ${kind}${inspectionSuffix}`;
    group.append(meta);

    const paramLine = el("text", { class: "node-params", x: 12, y: 62 });
    paramLine.textContent = paramText;
    group.append(paramLine);

    if (!isRoot) {
      const policy = node.policy || {};
      const policyLine = el("text", { class: "node-params", x: 12, y: 78 });
      policyLine.textContent = clip(
        `retries=${policy.retries ?? 0} timeout=${policy.timeout ?? "—"}`,
        34,
      );
      group.append(policyLine);
    }

    const title = el("title");
    title.textContent = isRoot
      ? `${name} (root)\n${fullParams}`
      : `${name} (#${instance}, ${kind})\n${fullParams}${inspectionSuffix ? `\n${inspectionLabel}` : ""}`;
    group.append(title);

    group.addEventListener("keydown", (event) => {
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      if (typeof options.onSelect === "function") options.onSelect(key);
    });

    group.addEventListener("dblclick", (event) => {
      event.preventDefault();
      if (!isRoot && typeof options.onResolve === "function") options.onResolve(key);
    });

    viewport.append(group);
  }

  function fit() {
    const box = svg.getBoundingClientRect();
    const cw = box.width || svg.clientWidth || 900;
    const ch = box.height || svg.clientHeight || 600;
    const pad = 32;
    const scale = Math.min(
      1.25,
      Math.max(0.12, Math.min((cw - pad * 2) / width, (ch - pad * 2) / height)),
    );
    transform.k = scale;
    transform.x = (cw - width * scale) / 2;
    transform.y = (ch - height * scale) / 2;
    applyTransform();
  }
  state.fit = fit;
  fit();

  let drag = null;
  const onPointerDown = (event) => {
    if (event.button !== 0) return;
    const pressNode = event.target?.closest?.(".graph-node") ?? null;
    drag = {
      pointerId: event.pointerId,
      x: event.clientX,
      y: event.clientY,
      startX: transform.x,
      startY: transform.y,
      moved: false,
      pressNode,
    };
    svg.classList.add("panning");
    try {
      svg.setPointerCapture(event.pointerId);
    } catch {
      /* pointer capture is best-effort */
    }
  };
  const onPointerMove = (event) => {
    if (!drag || event.pointerId !== drag.pointerId) return;
    const dx = event.clientX - drag.x;
    const dy = event.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
    transform.x = drag.startX + dx;
    transform.y = drag.startY + dy;
    applyTransform();
  };
  const onPointerUp = (event) => {
    if (!drag) return;
    const { moved, pressNode } = drag;
    try {
      svg.releasePointerCapture(drag.pointerId);
    } catch {
      /* pointer capture is best-effort */
    }
    drag = null;
    svg.classList.remove("panning");
    // Select on pointerup rather than click: pointer capture can retarget click,
    // and this keeps a real pan from selecting the node it started on.
    if (!moved && pressNode && typeof options.onSelect === "function") {
      const key = pressNode.getAttribute("data-node-key");
      if (key !== null) options.onSelect(key);
    }
  };
  const onPointerCancel = () => {
    drag = null;
    svg.classList.remove("panning");
  };
  const onWheel = (event) => {
    event.preventDefault();
    const box = svg.getBoundingClientRect();
    const px = event.clientX - box.left;
    const py = event.clientY - box.top;
    const next = Math.min(3, Math.max(0.12, transform.k * Math.exp(-event.deltaY * 0.0015)));
    transform.x = px - ((px - transform.x) * next) / transform.k;
    transform.y = py - ((py - transform.y) * next) / transform.k;
    transform.k = next;
    applyTransform();
  };

  svg.addEventListener("pointerdown", onPointerDown);
  svg.addEventListener("pointermove", onPointerMove);
  svg.addEventListener("pointerup", onPointerUp);
  svg.addEventListener("pointercancel", onPointerCancel);
  svg.addEventListener("wheel", onWheel, { passive: false });

  state.dispose = () => {
    svg.removeEventListener("pointerdown", onPointerDown);
    svg.removeEventListener("pointermove", onPointerMove);
    svg.removeEventListener("pointerup", onPointerUp);
    svg.removeEventListener("pointercancel", onPointerCancel);
    svg.removeEventListener("wheel", onWheel);
  };
}

export function fitGraph(svg) {
  const state = stateBySvg.get(svg);
  if (state?.fit) state.fit();
}

export function selectGraphNode(svg, key) {
  const wanted = key === undefined || key === null ? null : String(key);
  for (const group of svg.querySelectorAll(".graph-node")) {
    group.classList.toggle("selected", group.getAttribute("data-node-key") === wanted);
  }
}

const NODE_STATE_CLASSES = ["running", "ok", "error", "skipped"];

// Toggle execution-state classes (`running`, `ok`, `error`, `skipped`) on the
// rendered graph. Pass a Map keyed by node identity key; keys not in the map clear.
export function setGraphNodeStates(svg, states) {
  const byKey = states instanceof Map ? states : new Map(Object.entries(states || {}));
  for (const group of svg.querySelectorAll(".graph-node")) {
    const key = group.getAttribute("data-node-key");
    const next = key === null ? null : (byKey.get(key) ?? null);
    for (const name of NODE_STATE_CLASSES) group.classList.toggle(name, name === next);
  }
}
