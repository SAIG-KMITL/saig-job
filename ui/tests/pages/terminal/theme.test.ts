import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const TERMINAL_SOURCES = ['src/utils/terminals.ts', 'src/pages/terminal/Terminal.svelte'];

describe('xterm stylesheet', () => {
  it('is imported by the terminal sources', () => {
    const imported = TERMINAL_SOURCES.some((url) => readFileSync(url, 'utf8').includes("'@xterm/xterm/css/xterm.css'"));
    expect(imported).toBe(true);
  });
});
