import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { cssTimeMs, EXIT_MS, flash, glide, tokenMs } from '../../../src/lib/components/motion';

// ============================
// Config
// ============================
const TOKENS_CSS = readFileSync(join(process.cwd(), 'src/lib/tokens.css'), 'utf8');

// ============================
// Helpers
// ============================
function setToken(name: string, value: string): void {
  document.documentElement.style.setProperty(name, value);
}

afterEach(() => {
  document.documentElement.removeAttribute('style');
});

// ============================
// Main logic
// ============================
describe('tokens.css motion', () => {
  it('defines the easing and duration tokens', () => {
    expect(TOKENS_CSS).toContain('--ease-out: cubic-bezier(0.2, 0.8, 0.2, 1)');
    expect(TOKENS_CSS).toContain('--ease-in-out: cubic-bezier(0.4, 0, 0.2, 1)');
    expect(TOKENS_CSS).toContain('--t-fast: 120ms');
    expect(TOKENS_CSS).toContain('--t-med: 200ms');
    expect(TOKENS_CSS).toContain('--t-slow: 320ms');
  });

  it('turns every duration down and drops transforms under reduced motion', () => {
    expect(TOKENS_CSS).toContain('@media (prefers-reduced-motion: reduce)');
    const rule = TOKENS_CSS.slice(TOKENS_CSS.indexOf('@media (prefers-reduced-motion: reduce)'));
    expect(rule).toContain('--t-med: 0.01ms');
    expect(rule).toContain('transition-duration: 0.01ms !important');
    expect(rule).toContain('animation: none !important');
    expect(rule).toContain('transform: none !important');
  });
});

describe('tokenMs', () => {
  it('reads a duration token in milliseconds', () => {
    setToken('--t-med', '200ms');
    expect(tokenMs('--t-med')).toBe(200);
  });

  it('returns 0 when the token is missing', () => {
    expect(tokenMs('--t-slow')).toBe(0);
  });
});

describe('glide', () => {
  it('starts hidden and offset at t=0 and rests at t=1', () => {
    setToken('--t-med', '200ms');
    const config = glide(document.createElement('div'), { token: '--t-med', x: 16, scale: 0.97 });
    expect(config.duration).toBe(200);
    expect(config.css?.(0, 1)).toBe('opacity: 0; transform: translate(16px, 0px) scale(0.97)');
    expect(config.css?.(1, 0)).toBe('opacity: 1; transform: translate(0px, 0px) scale(1)');
  });

  it('uses an explicit duration over the token', () => {
    expect(glide(document.createElement('div'), { duration: EXIT_MS }).duration).toBe(EXIT_MS);
  });
});

describe('flash', () => {
  it('fades the row background from the wash colour to transparent over 1.2s', () => {
    const config = flash(document.createElement('tr'));
    expect(config.duration).toBe(1200);
    expect(config.css?.(0, 1)).toBe('background-color: color-mix(in srgb, var(--brand-wash) 100%, transparent)');
    expect(config.css?.(1, 0)).toBe('background-color: color-mix(in srgb, var(--brand-wash) 0%, transparent)');
  });
});

describe('cssTimeMs', () => {
  it('reads milliseconds and seconds', () => {
    expect(cssTimeMs('200ms')).toBe(200);
    expect(cssTimeMs('.2s')).toBe(200);
    expect(cssTimeMs('0.01ms')).toBe(0.01);
    expect(cssTimeMs('')).toBe(0);
  });
});
