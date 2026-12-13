import type { ToastKind } from '$lib/api/types';

export interface Toast {
  id: number;
  kind: ToastKind;
  text: string;
}

export const TOAST_MS = 4000;
export const TOAST_MAX = 4;

export const toasts = $state<{ items: Toast[] }>({ items: [] });

let nextId = 1;

export function dismissToast(id: number): void {
  toasts.items = toasts.items.filter((item) => item.id !== id);
}

export function toast(text: string, kind: ToastKind = 'info', ms: number = TOAST_MS): number {
  const id = nextId++;
  toasts.items = [...toasts.items, { id, kind, text }].slice(-TOAST_MAX);
  setTimeout(() => dismissToast(id), ms);
  return id;
}
