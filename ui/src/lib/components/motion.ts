import { cubicOut } from 'svelte/easing';
import type { TransitionConfig } from 'svelte/transition';

// ============================
// Config
// ============================

export type MotionToken = '--t-fast' | '--t-med' | '--t-slow';

export const EXIT_MS = 90;
const FLASH_MS = 1200;
const REDUCED_QUERY = '(prefers-reduced-motion: reduce)';

// ============================
// Types
// ============================

interface GlideOptions {
  token?: MotionToken;
  duration?: number;
  x?: number;
  y?: number;
  scale?: number;
}

// ============================
// Helpers
// ============================

export function reducedMotion(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia(REDUCED_QUERY).matches;
}

// Built CSS may write 200ms as .2s, so both units are read.
export function cssTimeMs(raw: string): number {
  const value = Number.parseFloat(raw);
  if (!Number.isFinite(value)) return 0;
  if (raw.endsWith('ms')) return value;
  if (raw.endsWith('s')) return value * 1000;
  return value;
}

export function tokenMs(token: MotionToken): number {
  const raw = getComputedStyle(document.documentElement).getPropertyValue(token).trim();
  return cssTimeMs(raw);
}

// ============================
// Main logic
// ============================

export function glide(
  _node: Element,
  { token = '--t-med', duration, x = 0, y = 0, scale = 1 }: GlideOptions = {},
): TransitionConfig {
  const still = reducedMotion();
  return {
    duration: duration ?? tokenMs(token),
    easing: cubicOut,
    css: (t) =>
      `opacity: ${t}; transform: translate(${still ? 0 : (1 - t) * x}px, ${still ? 0 : (1 - t) * y}px) scale(${still ? 1 : 1 - (1 - t) * (1 - scale)})`,
  };
}

export function flash(_node: Element): TransitionConfig {
  return {
    duration: reducedMotion() ? 0 : FLASH_MS,
    css: (t) => `background-color: color-mix(in srgb, var(--brand-wash) ${(1 - t) * 100}%, transparent)`,
  };
}
