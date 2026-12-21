// Pure run-state projection from run-log records onto plan occurrences.

import { nodeKey } from "./plan.js";

export function pathKey(path) {
  return JSON.stringify(Array.isArray(path) ? path : []);
}

export function buildRunState(plan) {
  const nodes = Array.isArray(plan?.nodes) ? plan.nodes : [];
  const nodesByKey = new Map();
  const nodesByPath = new Map();
  const keyById = new Map();
  for (const node of nodes) {
    const key = nodeKey(node);
    nodesByKey.set(key, node);
    keyById.set(String(node.id), key);
    const path = pathKey(node.path);
    if (!nodesByPath.has(path)) nodesByPath.set(path, []);
    nodesByPath.get(path).push(node);
  }
  for (const list of nodesByPath.values()) {
    list.sort((a, b) => Number(a.id) - Number(b.id));
  }

  const deps = new Map();
  for (const key of nodesByKey.keys()) deps.set(key, []);
  for (const edge of Array.isArray(plan?.edges) ? plan.edges : []) {
    const from = edge.from ?? edge.source;
    const to = edge.to ?? edge.target;
    if (from === undefined || to === undefined) continue;
    const dependency = keyById.get(String(from));
    const dependent = keyById.get(String(to));
    if (!dependency || !dependent) continue;
    deps.get(dependent).push(dependency);
  }
  return {
    nodesByKey,
    nodesByPath,
    deps,
    outcomes: new Map(),
    retrying: new Set(),
    assigned: new Set(),
  };
}

function recordValues(record) {
  const values = Array.isArray(record.args) ? [...record.args] : [];
  if (record.kwargs && typeof record.kwargs === "object") {
    values.push(...Object.values(record.kwargs));
  }
  return values;
}

function bindingScore(node, values) {
  const planValues = (Array.isArray(node.params) ? node.params : [])
    .map((param) => param.value)
    .filter((value) => value !== null && value !== undefined)
    .map((value) => JSON.stringify(value));
  let score = 0;
  for (const value of values) {
    if (planValues.includes(JSON.stringify(value))) score += 1;
  }
  return score;
}

function bestScored(pool, values) {
  let best = null;
  let bestScore = -Infinity;
  for (const node of pool) {
    const score = bindingScore(node, values);
    if (score > bestScore) {
      best = node;
      bestScore = score;
    }
  }
  return best;
}

export function matchRunNode(run, record) {
  const candidates = run.nodesByPath.get(pathKey(record.path)) || [];
  const named = candidates.filter((node) => !record.node || node.name === record.node);
  const pool = named.length ? named : candidates;
  if (pool.length === 0) return null;

  const values = recordValues(record);
  let chosen = null;
  if (Number(record.attempt ?? 0) > 1) {
    const retrying = pool.filter((node) => run.retrying.has(nodeKey(node)));
    chosen = bestScored(retrying.length ? retrying : pool, values);
  } else {
    const fresh = pool.filter((node) => {
      const key = nodeKey(node);
      return !run.outcomes.has(key) && !run.assigned.has(key);
    });
    chosen = bestScored(fresh, values);
  }
  if (!chosen) return null;

  const key = nodeKey(chosen);
  run.assigned.add(key);
  return key;
}

export function applyRunRecord(run, record) {
  if (!run || !record || typeof record !== "object" || record.record !== "node") return false;
  const key = matchRunNode(run, record);
  if (key === null) return false;

  const status = String(record.status ?? "");
  if (status === "ok") {
    run.outcomes.set(key, "ok");
    run.retrying.delete(key);
  } else if (status === "skipped") {
    run.outcomes.set(key, "skipped");
    run.retrying.delete(key);
  } else {
    const retries = Number(run.nodesByKey.get(key)?.policy?.retries ?? 0);
    const attempt = Number(record.attempt ?? 0);
    if (attempt > 0 && attempt <= retries) {
      run.retrying.add(key);
    } else {
      run.outcomes.set(key, "error");
      run.retrying.delete(key);
    }
  }
  return true;
}

export function computeRunStates(run) {
  const states = new Map();
  for (const key of run.nodesByKey.keys()) {
    const outcome = run.outcomes.get(key);
    if (outcome) {
      states.set(key, outcome);
      continue;
    }
    const deps = run.deps.get(key) || [];
    if (run.retrying.has(key) || deps.every((dep) => run.outcomes.get(dep) === "ok")) {
      states.set(key, "running");
    }
  }
  return states;
}
