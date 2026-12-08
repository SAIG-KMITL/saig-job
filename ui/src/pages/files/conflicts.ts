import { uniqueName } from './paths';

// ============================
// Types
// ============================
export type ConflictAction = 'replace' | 'keep' | 'skip';

export interface ConflictDecision {
  action: ConflictAction;
  applyAll: boolean;
}

export type AskConflict = (name: string) => Promise<ConflictDecision>;

// ============================
// Main logic
// ============================
export async function resolveConflicts(
  names: string[],
  taken: Set<string>,
  ask: AskConflict,
): Promise<Map<string, ConflictAction>> {
  const decisions = new Map<string, ConflictAction>();
  let applyAll: ConflictAction | null = null;
  for (const name of names) {
    if (!taken.has(name)) continue;
    if (applyAll !== null) {
      decisions.set(name, applyAll);
      continue;
    }
    const choice = await ask(name);
    decisions.set(name, choice.action);
    if (choice.applyAll) applyAll = choice.action;
  }
  return decisions;
}

export function planTargets(
  names: string[],
  taken: Set<string>,
  decisions: Map<string, ConflictAction>,
): Map<string, string | null> {
  const used = new Set(taken);
  const targets = new Map<string, string | null>();
  for (const name of names) {
    const target = targetFor(name, taken, decisions.get(name), used);
    if (target !== null) used.add(target);
    targets.set(name, target);
  }
  return targets;
}

function targetFor(
  name: string,
  taken: Set<string>,
  action: ConflictAction | undefined,
  used: Set<string>,
): string | null {
  if (!taken.has(name)) return name;
  if (action === 'replace') return name;
  if (action === 'keep') return uniqueName(name, used);
  return null;
}
