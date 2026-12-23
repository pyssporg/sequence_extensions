// Pure run-state projection from run-log records onto plan occurrences.

import { nodeKey, occurrenceParams, planOccurrences } from "./plan.js";

export function buildRunState(plan) {
  const nodes = planOccurrences(plan).map((node) => ({
    ...node,
    params: occurrenceParams(plan, node),
  }));
  const nodesByKey = new Map();
  const keyById = new Map();
  for (const node of nodes) {
    const key = nodeKey(node);
    nodesByKey.set(key, node);
    keyById.set(String(node.id), key);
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
    deps,
    outcomes: new Map(),
    retrying: new Set(),
  };
}

export function matchRunNode(run, record) {
  const key = nodeKey({
    name: record.name ?? record.node,
    path: record.path,
    instance: record.instance,
  });
  return run.nodesByKey.has(key) ? key : null;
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
