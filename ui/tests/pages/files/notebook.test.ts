import { describe, expect, it } from 'vitest';
import { parseNotebook, renderMarkdown, tryParseNotebook } from '../../../src/pages/files/notebook';

const NOTEBOOK = JSON.stringify({
  cells: [
    { cell_type: 'markdown', source: ['# Title\n', 'text'] },
    {
      cell_type: 'code',
      source: 'print(1)',
      outputs: [
        { output_type: 'stream', text: ['1\n'] },
        { output_type: 'execute_result', data: { 'text/plain': '2', 'image/png': 'iVBOR\nw0KG' } },
        { output_type: 'error', traceback: ['\u001b[31mNameError\u001b[0m'] },
      ],
    },
  ],
});

describe('parseNotebook', () => {
  it('reads markdown and code cells with their outputs', () => {
    const cells = parseNotebook(NOTEBOOK);
    expect(cells.map((cell) => cell.kind)).toEqual(['markdown', 'code']);
    expect(cells[0].source).toBe('# Title\ntext');
    expect(cells[1].outputs).toEqual([
      { kind: 'text', text: '1\n' },
      { kind: 'image', mime: 'image/png', data: 'iVBORw0KG' },
      { kind: 'error', text: 'NameError' },
    ]);
  });

  it('returns no cells for a notebook without cells', () => {
    expect(parseNotebook('{}')).toEqual([]);
  });
});

describe('tryParseNotebook', () => {
  it('reports a broken notebook instead of throwing', () => {
    expect(tryParseNotebook('{nope').error).not.toBeNull();
    expect(tryParseNotebook('{}')).toEqual({ cells: [], error: null });
  });
});

describe('renderMarkdown', () => {
  it('renders markdown and strips scripts', () => {
    const html = renderMarkdown('# Hi\n\n<script>alert(1)</script>');
    expect(html).toContain('<h1');
    expect(html).not.toContain('<script');
  });
});
