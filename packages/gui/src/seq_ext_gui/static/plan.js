// Pure flow-plan/3 data helpers. No DOM, no network, no display fields in plans.

export const SCHEMA_MARKER = "flow-plan/3";

function pathText(path) {
  return Array.isArray(path) ? path.map((part) => String(part)) : [];
}

export function nodeKey(node) {
  return JSON.stringify([
    String(node?.name ?? ""),
    pathText(node?.path),
    Number(node?.instance ?? 1),
  ]);
}

export function downstreamNodeKeys(plan, key) {
  const nodes = Array.isArray(plan?.nodes) ? plan.nodes : [];
  const affected = new Set([key]);
  const start = nodes.find((node) => nodeKey(node) === key);
  if (!start) return affected;

  const byId = new Map(nodes.map((node) => [String(node.id), nodeKey(node)]));
  const dependents = new Map();
  for (const edge of Array.isArray(plan?.edges) ? plan.edges : []) {
    const from = edge.from ?? edge.source;
    const to = edge.to ?? edge.target;
    if (from === undefined || to === undefined) continue;
    const source = String(from);
    if (!dependents.has(source)) dependents.set(source, []);
    dependents.get(source).push(String(to));
  }

  const visited = new Set();
  const queue = [String(start.id)];
  while (queue.length) {
    const current = queue.shift();
    if (visited.has(current)) continue;
    visited.add(current);
    for (const dependent of dependents.get(current) || []) {
      if (visited.has(dependent)) continue;
      const dependentKey = byId.get(dependent);
      if (dependentKey !== undefined) affected.add(dependentKey);
      queue.push(dependent);
    }
  }
  return affected;
}

export function clonePlan(plan) {
  return plan === null || plan === undefined ? null : JSON.parse(JSON.stringify(plan));
}

export function normalizePlan(plan) {
  if (!plan || typeof plan !== "object") return null;
  const document = clonePlan(plan);
  document.schema = document.schema || SCHEMA_MARKER;
  document.parameters = (Array.isArray(document.parameters) ? document.parameters : []).map(
    (param) => ({ ...param }),
  );
  document.nodes = (Array.isArray(document.nodes) ? document.nodes : []).map((node) => ({
    ...node,
    kind: node.kind ?? "node",
    path: pathText(node.path),
    instance: node.instance ?? 1,
    auto_resolve: node.auto_resolve ?? false,
    policy: { ...(node.policy || {}) },
    params: (Array.isArray(node.params) ? node.params : []).map((param) => ({ ...param })),
  }));
  document.edges = (Array.isArray(document.edges) ? document.edges : []).map((edge) => {
    const out = {
      from: edge.from ?? edge.source,
      to: edge.to ?? edge.target,
    };
    if (Object.prototype.hasOwnProperty.call(edge, "param")) out.param = edge.param;
    return out;
  });
  return document;
}

export function paramDisplay(param) {
  const readOnly = Boolean(param?.read_only);
  return {
    editable: !readOnly,
    note: readOnly ? param?.reason || "read-only" : null,
  };
}

export function planDocument(plan) {
  return clonePlan(plan);
}

export function buildRootPlan(card) {
  const params = Array.isArray(card?.params) ? card.params : [];
  return {
    schema: SCHEMA_MARKER,
    parameters: params.map((param) => ({
      name: param.name,
      type: param.type ?? "",
      required: Boolean(param.required),
      default: param.default ?? null,
      value: param.default ?? null,
    })),
    nodes: [],
    edges: [],
  };
}

export function indexResolved(resolved) {
  const byKey = new Map();
  for (const entry of Array.isArray(resolved) ? resolved : []) {
    if (!entry || typeof entry !== "object") continue;
    byKey.set(nodeKey(entry), entry);
  }
  return byKey;
}
