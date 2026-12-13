import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

// A <button> without a type submits its form, so Enter in a field would click it.
const SOURCE_ROOT = 'src';
const BUTTON_TAG = /<button\b[^>]*>/g;

function svelteFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return svelteFiles(path);
    return entry.name.endsWith('.svelte') ? [path] : [];
  });
}

describe('buttons', () => {
  it('always set a type', () => {
    const missing = svelteFiles(SOURCE_ROOT).flatMap((file) =>
      [...readFileSync(file, 'utf8').matchAll(BUTTON_TAG)]
        .filter((match) => !/\btype=|{type}/.test(match[0]))
        .map((match) => `${file}: ${match[0].slice(0, 60)}`),
    );
    expect(missing).toEqual([]);
  });
});
