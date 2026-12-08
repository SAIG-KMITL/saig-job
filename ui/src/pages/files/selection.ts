// ============================
// Types
// ============================
export interface Modifiers {
  ctrl: boolean;
  shift: boolean;
}

export interface Selection {
  selected: Set<string>;
  anchor: string | null;
}

// ============================
// Main logic
// ============================
export const EMPTY_SELECTION: Selection = { selected: new Set(), anchor: null };

export function selectClick(order: string[], current: Selection, path: string, mods: Modifiers): Selection {
  if (mods.shift && current.anchor !== null) {
    return { selected: new Set(rangeBetween(order, current.anchor, path)), anchor: current.anchor };
  }
  if (mods.ctrl) {
    const selected = new Set(current.selected);
    if (selected.has(path)) selected.delete(path);
    else selected.add(path);
    return { selected, anchor: path };
  }
  return { selected: new Set([path]), anchor: path };
}

export function selectAll(order: string[]): Selection {
  return { selected: new Set(order), anchor: order[0] ?? null };
}

export function rangeBetween(order: string[], from: string, to: string): string[] {
  const a = order.indexOf(from);
  const b = order.indexOf(to);
  if (a < 0 || b < 0) return [to];
  return order.slice(Math.min(a, b), Math.max(a, b) + 1);
}

export function moveIndex(index: number, delta: number, length: number): number {
  if (length === 0) return -1;
  return Math.min(length - 1, Math.max(0, index + delta));
}

export function focusedPath(order: string[], index: number): string | null {
  return order[index] ?? null;
}

export function selectedInOrder(order: string[], selection: Selection): string[] {
  return order.filter((path) => selection.selected.has(path));
}
