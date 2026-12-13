import { ApiError } from '$lib/api/api';
import {
  copyPath,
  deletePaths,
  listDir,
  makeDir,
  readText,
  renamePath,
  writeText,
  type FileEntry,
} from '$lib/api/files';
import { toast } from '$lib/stores/toasts.svelte';
import { type ConflictDecision } from './conflicts';
import { visibleEntries, type EntryFilter } from './entries';
import { previewKindFor, type PreviewKind } from './languages';
import { baseName, extName, isInside, joinPath, parentPath, uniqueName } from './paths';
import {
  EMPTY_SELECTION,
  moveIndex,
  selectAll,
  selectClick,
  selectedInOrder,
  type Modifiers,
  type Selection,
} from './selection';
import { queueDroppedTree } from './uploadPlan';
import type { DroppedTree } from './dropEntries';
import { uploadQueue } from './uploadStore.svelte';

// ============================
// Config
// ============================
export const PINS_KEY = 'saig.files.pins';
export const VIEW_KEY = 'saig.files.view';
export const HIDDEN_KEY = 'saig.files.hidden';
const CONFLICT_STATUS = 409;
const ROOT = '/';
const PLAIN: Modifiers = { ctrl: false, shift: false };

// ============================
// Types
// ============================
export type ViewMode = 'list' | 'grid';
export type EditMode = 'edit' | 'preview';

export interface EditorTab {
  path: string;
  name: string;
  kind: PreviewKind;
  text: string;
  savedText: string;
  mtime: number;
  mode: EditMode;
  loading: boolean;
  error: string | null;
}

export interface PromptRequest {
  title: string;
  label: string;
  initial: string;
  confirmLabel: string;
  run: (value: string) => Promise<void>;
}

export interface ConfirmRequest {
  title: string;
  message: string;
  confirmLabel: string;
  danger: boolean;
  run: () => Promise<void>;
}

export interface ConflictRequest {
  name: string;
  answer: (decision: ConflictDecision) => void;
}

export interface ChangedRequest {
  path: string;
  reload: () => Promise<void>;
  overwrite: () => Promise<void>;
}

export interface ClipboardState {
  mode: 'copy' | 'cut';
  paths: string[];
}

// ============================
// Helpers
// ============================
export function errorText(err: unknown): string {
  return err instanceof Error ? err.message : String(err);
}

export function isDirty(tab: EditorTab): boolean {
  return tab.kind !== 'image' && tab.kind !== 'notebook' && tab.text !== tab.savedText;
}

function readList(key: string): string[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(key) ?? '[]');
    return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [];
  } catch {
    return [];
  }
}

function writeList(key: string, value: string[]): void {
  localStorage.setItem(key, JSON.stringify(value));
}

function readView(): ViewMode {
  return localStorage.getItem(VIEW_KEY) === 'grid' ? 'grid' : 'list';
}

function readFlag(key: string): boolean {
  return localStorage.getItem(key) === '1';
}

function swapPrefix(path: string, from: string, to: string): string {
  if (path === from) return to;
  return path.startsWith(`${from}/`) ? `${to}${path.slice(from.length)}` : path;
}

// ============================
// Model
// ============================
export class FilesModel {
  readonly home: string;
  readonly jobsRoot: string;
  path = $state(ROOT);
  entries = $state<FileEntry[]>([]);
  loading = $state(false);
  listError = $state<string | null>(null);
  selection = $state<Selection>(EMPTY_SELECTION);
  view = $state<ViewMode>(readView());
  showHidden = $state(readFlag(HIDDEN_KEY));
  query = $state('');
  pins = $state<string[]>(readList(PINS_KEY));
  clipboard = $state<ClipboardState | null>(null);
  tabs = $state<EditorTab[]>([]);
  activeTab = $state<string | null>(null);
  prompt = $state<PromptRequest | null>(null);
  confirm = $state<ConfirmRequest | null>(null);
  conflict = $state<ConflictRequest | null>(null);
  changed = $state<ChangedRequest | null>(null);
  private requestSeq = 0;

  constructor(home: string, jobsRoot: string) {
    this.home = home;
    this.jobsRoot = jobsRoot;
  }

  get filter(): EntryFilter {
    return { query: this.query, showHidden: this.showHidden };
  }

  get visible(): FileEntry[] {
    return visibleEntries(this.entries, this.filter);
  }

  get order(): string[] {
    return this.visible.map((entry) => joinPath(this.path, entry.name));
  }

  get selectedPaths(): string[] {
    return selectedInOrder(this.order, this.selection);
  }

  get activeEditor(): EditorTab | null {
    return this.tabs.find((tab) => tab.path === this.activeTab) ?? null;
  }

  pathOf(entry: FileEntry): string {
    return joinPath(this.path, entry.name);
  }

  setView(view: ViewMode): void {
    this.view = view;
    localStorage.setItem(VIEW_KEY, view);
  }

  toggleHidden(): void {
    this.showHidden = !this.showHidden;
    localStorage.setItem(HIDDEN_KEY, this.showHidden ? '1' : '0');
  }

  pinCurrent(): void {
    if (this.pins.includes(this.path)) return;
    this.pins = [...this.pins, this.path];
    writeList(PINS_KEY, this.pins);
  }

  unpin(path: string): void {
    this.pins = this.pins.filter((pin) => pin !== path);
    writeList(PINS_KEY, this.pins);
  }

  async goto(path: string): Promise<void> {
    if (path !== this.path) {
      this.path = path;
      this.selection = EMPTY_SELECTION;
      this.entries = [];
    }
    await this.refresh();
  }

  async refresh(): Promise<void> {
    const seq = ++this.requestSeq;
    this.loading = true;
    try {
      const reply = await listDir(this.path);
      if (seq !== this.requestSeq) return;
      this.entries = reply.entries;
      this.listError = null;
    } catch (err) {
      if (seq !== this.requestSeq) return;
      this.entries = [];
      this.listError = errorText(err);
    } finally {
      if (seq === this.requestSeq) this.loading = false;
    }
  }

  open(entry: FileEntry): Promise<void> {
    const target = this.pathOf(entry);
    return entry.type === 'dir' ? this.goto(target) : this.openFile(target);
  }

  up(): Promise<void> {
    return this.goto(parentPath(this.path));
  }

  click(entry: FileEntry, mods: Modifiers): void {
    this.selection = selectClick(this.order, this.selection, this.pathOf(entry), mods);
  }

  selectEverything(): void {
    this.selection = selectAll(this.order);
  }

  clearSelection(): void {
    this.selection = EMPTY_SELECTION;
  }

  step(delta: number, extend: boolean): void {
    const order = this.order;
    const anchorIndex = this.selection.anchor === null ? -1 : order.indexOf(this.selection.anchor);
    const from = anchorIndex < 0 ? (delta > 0 ? -1 : order.length) : anchorIndex;
    const index = moveIndex(from, delta, order.length);
    if (index < 0) return;
    this.selection = selectClick(order, this.selection, order[index], { ctrl: false, shift: extend });
  }

  edgeStep(last: boolean): void {
    const order = this.order;
    const target = last ? order[order.length - 1] : order[0];
    if (target !== undefined) this.selection = selectClick(order, this.selection, target, PLAIN);
  }

  askName(request: Omit<PromptRequest, 'run'> & { run: (value: string) => Promise<void> }): void {
    this.prompt = {
      ...request,
      run: async (value) => {
        this.prompt = null;
        await request.run(value);
      },
    };
  }

  newFolder(): void {
    this.askName({
      title: 'New folder',
      label: 'Folder name',
      initial: '',
      confirmLabel: 'Create',
      run: (name) => this.createFolder(name),
    });
  }

  newFile(): void {
    this.askName({
      title: 'New file',
      label: 'File name',
      initial: '',
      confirmLabel: 'Create',
      run: (name) => this.createFile(name),
    });
  }

  rename(path: string): void {
    this.askName({
      title: 'Rename',
      label: 'New name',
      initial: baseName(path),
      confirmLabel: 'Rename',
      run: (name) => this.renameTo(path, name),
    });
  }

  async createFolder(name: string): Promise<void> {
    if (this.warnIfTaken(name)) return;
    await this.guard(() => makeDir(joinPath(this.path, name)));
    await this.refresh();
  }

  async createFile(name: string): Promise<void> {
    if (this.warnIfTaken(name)) return;
    const path = joinPath(this.path, name);
    await this.guard(() => writeText(path, ''));
    await this.refresh();
    await this.openFile(path);
  }

  async renameTo(path: string, name: string): Promise<void> {
    const target = joinPath(parentPath(path), name);
    if (target === path) return;
    if (parentPath(path) === this.path && this.warnIfTaken(name)) return;
    await this.guard(() => renamePath(path, target));
    this.retargetTabs(path, target);
    await this.refresh();
  }

  confirmDelete(paths: string[]): void {
    if (paths.length === 0) return;
    const count = paths.length;
    this.confirm = {
      title: count === 1 ? `Delete ${baseName(paths[0])}?` : `Delete ${count} items?`,
      message: 'Deleted items cannot be recovered.',
      confirmLabel: 'Delete',
      danger: true,
      run: () => this.deleteNow(paths),
    };
  }

  async deleteNow(paths: string[]): Promise<void> {
    this.confirm = null;
    await this.guard(() => deletePaths(paths));
    paths.forEach((path) => this.closeTabsUnder(path));
    this.selection = EMPTY_SELECTION;
    await this.refresh();
  }

  copySelection(mode: 'copy' | 'cut'): void {
    const paths = this.selectedPaths;
    if (paths.length === 0) return;
    this.clipboard = { mode, paths };
  }

  async paste(): Promise<void> {
    const clip = this.clipboard;
    if (!clip) return;
    const taken = new Set(this.entries.map((entry) => entry.name));
    for (const src of clip.paths) {
      if (clip.mode === 'cut' && parentPath(src) === this.path) continue;
      if (isInside(this.path, src)) {
        toast(`Cannot paste ${baseName(src)} into itself`, 'warn');
        continue;
      }
      const name = uniqueName(baseName(src), taken);
      taken.add(name);
      await this.transferOne(clip.mode, src, joinPath(this.path, name));
    }
    if (clip.mode === 'cut') this.clipboard = null;
    await this.refresh();
  }

  async moveInto(paths: string[], dir: string): Promise<void> {
    const names = await this.namesIn(dir);
    for (const src of paths) {
      if (parentPath(src) === dir || isInside(dir, src)) continue;
      const name = baseName(src);
      if (names.has(name)) {
        toast(`${name} already exists there`, 'warn');
        continue;
      }
      await this.transferOne('cut', src, joinPath(dir, name));
    }
    this.selection = EMPTY_SELECTION;
    await this.refresh();
  }

  async uploadTree(tree: DroppedTree, targetDir: string): Promise<void> {
    const taken = await this.namesIn(targetDir);
    await queueDroppedTree(tree, targetDir, taken, {
      mkdir: makeDir,
      enqueue: (sources) => uploadQueue.add(sources),
      ask: (name) => this.askConflict(name),
    });
    void uploadQueue.idle().then(() => this.refresh());
  }

  askConflict(name: string): Promise<ConflictDecision> {
    return new Promise((resolve) => {
      this.conflict = {
        name,
        answer: (decision) => {
          this.conflict = null;
          resolve(decision);
        },
      };
    });
  }

  async openFile(path: string): Promise<void> {
    if (this.tabs.some((tab) => tab.path === path)) {
      this.activeTab = path;
      return;
    }
    const name = baseName(path);
    const kind = previewKindFor(extName(name));
    const tab: EditorTab = {
      path,
      name,
      kind,
      text: '',
      savedText: '',
      mtime: 0,
      mode: kind === 'markdown' ? 'preview' : 'edit',
      loading: kind !== 'image',
      error: null,
    };
    this.tabs = [...this.tabs, tab];
    this.activeTab = path;
    if (kind === 'image') return;
    try {
      const reply = await readText(path);
      this.patchTab(path, { text: reply.text, savedText: reply.text, mtime: reply.mtime, loading: false });
    } catch (err) {
      this.patchTab(path, { loading: false, error: errorText(err) });
    }
  }

  setTabText(path: string, text: string): void {
    this.patchTab(path, { text });
  }

  setTabMode(path: string, mode: EditMode): void {
    this.patchTab(path, { mode });
  }

  closeTab(path: string): void {
    const tab = this.tabs.find((item) => item.path === path);
    if (!tab) return;
    if (!isDirty(tab)) return this.dropTab(path);
    this.confirm = {
      title: 'Discard changes?',
      message: `${tab.name} has unsaved changes.`,
      confirmLabel: 'Discard',
      danger: true,
      run: async () => {
        this.confirm = null;
        this.dropTab(path);
      },
    };
  }

  async saveTab(path: string): Promise<void> {
    const tab = this.tabs.find((item) => item.path === path);
    if (!tab) return;
    const text = tab.text;
    try {
      const reply = await writeText(path, text, tab.mtime);
      this.patchTab(path, { savedText: text, mtime: reply.mtime });
      toast(`Saved ${tab.name}`, 'ok');
    } catch (err) {
      if (err instanceof ApiError && err.status === CONFLICT_STATUS) {
        this.changed = { path, reload: () => this.reloadTab(path), overwrite: () => this.overwriteTab(path) };
        return;
      }
      toast(errorText(err), 'danger');
    }
  }

  async reloadTab(path: string): Promise<void> {
    this.changed = null;
    try {
      const reply = await readText(path);
      this.patchTab(path, { text: reply.text, savedText: reply.text, mtime: reply.mtime, error: null });
    } catch (err) {
      toast(errorText(err), 'danger');
    }
  }

  async overwriteTab(path: string): Promise<void> {
    this.changed = null;
    const tab = this.tabs.find((item) => item.path === path);
    if (!tab) return;
    try {
      const reply = await writeText(path, tab.text);
      this.patchTab(path, { savedText: tab.text, mtime: reply.mtime });
    } catch (err) {
      toast(errorText(err), 'danger');
    }
  }

  private async transferOne(mode: 'copy' | 'cut', src: string, dst: string): Promise<void> {
    const ok = await this.guard(() => (mode === 'copy' ? copyPath(src, dst) : renamePath(src, dst)));
    if (ok && mode === 'cut') this.retargetTabs(src, dst);
  }

  private async namesIn(dir: string): Promise<Set<string>> {
    try {
      const reply = await listDir(dir);
      return new Set(reply.entries.map((entry) => entry.name));
    } catch {
      return new Set();
    }
  }

  private warnIfTaken(name: string): boolean {
    const taken = this.entries.some((entry) => entry.name === name);
    if (taken) toast(`${name} already exists`, 'warn');
    return taken;
  }

  private async guard(action: () => Promise<unknown>): Promise<boolean> {
    try {
      await action();
      return true;
    } catch (err) {
      toast(errorText(err), 'danger');
      return false;
    }
  }

  private patchTab(path: string, patch: Partial<EditorTab>): void {
    this.tabs = this.tabs.map((tab) => (tab.path === path ? { ...tab, ...patch } : tab));
  }

  private dropTab(path: string): void {
    this.tabs = this.tabs.filter((tab) => tab.path !== path);
    if (this.activeTab === path) this.activeTab = this.tabs[this.tabs.length - 1]?.path ?? null;
  }

  private closeTabsUnder(path: string): void {
    this.tabs
      .filter((tab) => tab.path === path || tab.path.startsWith(`${path}/`))
      .forEach((tab) => this.dropTab(tab.path));
  }

  private retargetTabs(from: string, to: string): void {
    this.tabs = this.tabs.map((tab) => {
      const path = swapPrefix(tab.path, from, to);
      return path === tab.path ? tab : { ...tab, path, name: baseName(path) };
    });
    if (this.activeTab !== null) this.activeTab = swapPrefix(this.activeTab, from, to);
  }
}
