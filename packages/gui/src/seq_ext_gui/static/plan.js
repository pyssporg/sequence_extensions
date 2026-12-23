// Pure flow-plan/4 view helpers. Documents change only by deep clone or edit.

export const SCHEMA_MARKER = "flow-plan/4";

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

// Read-only occurrence view: the real root precedes all non-root occurrences.
export function planOccurrences(plan) {
  const root = plan?.root && typeof plan.root === "object" ? [plan.root] : [];
  const nodes = Array.isArray(plan?.nodes) ? plan.nodes : [];
  return [...root, ...nodes];
}

// Root parameters live beside root; occurrence parameters live on each node.
export function occurrenceParams(plan, occurrence) {
  return Number(occurrence?.id) === 0
    ? (Array.isArray(plan?.parameters) ? plan.parameters : [])
    : (Array.isArray(occurrence?.params) ? occurrence.params : []);
}

export function upsertOverride(plan, occurrence, changes) {
  const overrides = Array.isArray(plan.overrides) ? plan.overrides : [];
  const key = nodeKey(occurrence);
  let entry = overrides.find((candidate) => nodeKey(candidate) === key);
  if (!entry) {
    entry = {
      name: occurrence.name,
      path: [...occurrence.path],
      instance: occurrence.instance,
    };
    overrides.push(entry);
    plan.overrides = overrides;
  }
  if (Array.isArray(changes.params)) {
    const params = Array.isArray(entry.params) ? entry.params : [];
    for (const change of changes.params) {
      const existing = params.find((param) => param.name === change.name);
      if (existing) existing.value = change.value;
      else params.push({ name: change.name, value: change.value });
    }
    entry.params = params;
  }
  if (changes.policy) {
    entry.policy = { ...(entry.policy || {}), ...changes.policy };
  }
  if (Object.prototype.hasOwnProperty.call(changes, "auto_resolve")) {
    entry.auto_resolve = changes.auto_resolve;
  }
  return entry;
}

export function downstreamNodeKeys(plan, key) {
  const nodes = planOccurrences(plan);
  const affected = new Set([key]);
  const start = nodes.find((node) => nodeKey(node) === key);
  if (!start) return affected;

  const byId = new Map(nodes.map((node) => [String(node.id), nodeKey(node)]));
  const dependents = new Map();
  for (const edge of Array.isArray(plan?.edges) ? plan.edges : []) {
    const source = String(edge.from);
    if (!dependents.has(source)) dependents.set(source, []);
    dependents.get(source).push(String(edge.to));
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

export function planDocument(plan) {
  return plan === null || plan === undefined ? null : JSON.parse(JSON.stringify(plan));
}

export function paramDisplay(param) {
  const tagged = param?.value?.$flow;
  const encodedReadOnly = tagged && tagged !== "path";
  const unsafeDiscoveryInteger = param?.default_note === "unsafe integer";
  const readOnly = Boolean(param?.read_only || encodedReadOnly || unsafeDiscoveryInteger);
  const note = unsafeDiscoveryInteger
    ? param.default_note
    : encodedReadOnly
      ? "encoded v4 values are read-only in this form"
      : param?.reason || "read-only";
  return {
    editable: !readOnly,
    note: readOnly ? note : null,
  };
}

// Path keeps its existing v4 tag when edited; no browser codec is introduced.
export function editedParamValue(param, value) {
  if (param?.value?.$flow === "path" && typeof value === "string") {
    return { ...param.value, value };
  }
  return value;
}

export function indexResolved(resolved) {
  const byKey = new Map();
  for (const entry of Array.isArray(resolved) ? resolved : []) {
    if (!entry || typeof entry !== "object") continue;
    byKey.set(nodeKey(entry), entry);
  }
  return byKey;
}
