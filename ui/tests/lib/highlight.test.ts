import { describe, expect, it } from 'vitest';
import { toCodeLanguage } from '../../src/lib/codeLanguages';
import { highlightLines } from '../../src/lib/highlight';

describe('toCodeLanguage', () => {
  it('maps shell and unknown names to plain text', () => {
    expect(toCodeLanguage('bash')).toBe('text');
    expect(toCodeLanguage('PY')).toBe('python');
    expect(toCodeLanguage(null)).toBe('text');
  });
});

describe('highlightLines', () => {
  it('returns plain lines for text', async () => {
    expect(await highlightLines('a\nb', 'text')).toEqual([[{ text: 'a', cls: '' }], [{ text: 'b', cls: '' }]]);
  });

  it('keeps one entry per source line and only token classes', async () => {
    const lines = await highlightLines('import os\nx = 1  # note\n', 'python');
    expect(lines).toHaveLength(3);
    const classes = new Set(lines.flat().map((span) => span.cls));
    expect(classes).toContain('tok-keyword');
    expect(classes).toContain('tok-number');
    expect(classes).toContain('tok-comment');
    expect(lines.map((line) => line.map((span) => span.text).join('')).join('\n')).toBe('import os\nx = 1  # note\n');
  });

  it('colors yaml keys as attributes', async () => {
    const [first] = await highlightLines('name: 3', 'yaml');
    expect(first.find((span) => span.text === 'name')?.cls).toBe('tok-attr');
  });
});
