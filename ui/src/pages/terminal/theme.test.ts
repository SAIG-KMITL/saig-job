import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { ANSI_THEME_KEYS, xtermTheme } from '$lib/terminals';

const TERMINAL_SOURCES = ['src/lib/terminals.ts', 'src/pages/Terminal.svelte'];

function fakeVars(): (name: string) => string {
  const vars: Record<string, string> = {
    '--term-bg': '#ffffff',
    '--term-fg': '#1a1a1a',
    '--brand': 'oklch(54.43% 0.2473 261.81)',
    '--term-selection': 'rgba(0, 0, 255, 0.22)',
  };
  for (let index = 0; index < ANSI_THEME_KEYS.length; index++) vars[`--ansi-${index}`] = `#00000${index.toString(16)}`;
  return (name) => vars[name] ?? '';
}

describe('xtermTheme', () => {
  it('maps the CSS variables onto the xterm theme keys', () => {
    const theme = xtermTheme(fakeVars());
    expect(theme.background).toBe('#ffffff');
    expect(theme.foreground).toBe('#1a1a1a');
    expect(theme.cursor).toBe('oklch(54.43% 0.2473 261.81)');
    expect(theme.cursorAccent).toBe('#ffffff');
    expect(theme.selectionBackground).toBe('rgba(0, 0, 255, 0.22)');
    expect(theme.black).toBe('#000000');
    expect(theme.white).toBe('#000007');
    expect(theme.brightWhite).toBe('#00000f');
  });

  it('reads each ansi variable by its index', () => {
    const read = (name: string) => `value:${name}`;
    const theme = xtermTheme(read);
    expect(theme.brightBlack).toBe('value:--ansi-8');
    expect(Object.keys(theme)).toHaveLength(5 + ANSI_THEME_KEYS.length);
  });
});

describe('xterm stylesheet', () => {
  it('is imported by the terminal sources', () => {
    const imported = TERMINAL_SOURCES.some((url) => readFileSync(url, 'utf8').includes("'@xterm/xterm/css/xterm.css'"));
    expect(imported).toBe(true);
  });
});
