import { ApiError } from '$lib/api/api';
import type { UploadSource } from '$lib/api/uploads';
import { type AskConflict, planTargets, resolveConflicts } from './conflicts';
import { joinPath } from './paths';
import type { DroppedTree } from './dropEntries';
import { retargetRelPath } from './transfer';

// ============================
// Config
// ============================
const EXISTS_STATUS = 409;

// ============================
// Types
// ============================
export interface UploadDeps {
  mkdir(path: string): Promise<unknown>;
  enqueue(sources: UploadSource[]): void;
  ask: AskConflict;
}

// ============================
// Helpers
// ============================
async function makeDirSafely(mkdir: UploadDeps['mkdir'], path: string): Promise<void> {
  try {
    await mkdir(path);
  } catch (err) {
    if (!(err instanceof ApiError && err.status === EXISTS_STATUS)) throw err;
  }
}

// ============================
// Main logic
// ============================
export async function queueDroppedTree(
  tree: DroppedTree,
  targetDir: string,
  taken: Set<string>,
  deps: UploadDeps,
): Promise<number> {
  const decisions = await resolveConflicts(tree.roots, taken, deps.ask);
  const targets = planTargets(tree.roots, taken, decisions);
  for (const dir of tree.dirs) {
    const target = retargetRelPath(dir, targets);
    if (target !== null) await makeDirSafely(deps.mkdir, joinPath(targetDir, target));
  }
  const sources = tree.files.flatMap(({ relPath, file }) => {
    const target = retargetRelPath(relPath, targets);
    return target === null ? [] : [{ path: joinPath(targetDir, target), size: file.size, data: file }];
  });
  deps.enqueue(sources);
  return sources.length;
}
