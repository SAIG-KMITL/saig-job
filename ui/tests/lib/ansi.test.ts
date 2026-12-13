import { describe, expect, it } from 'vitest';
import { applySgr, color256, parseAnsi, plainStyle, splitMatches, stripAnsi } from '../../src/lib/ansi';

const ESC = '\x1b';

describe('parseAnsi', () => {
  it('returns one line per newline with plain text unchanged', () => {
    const lines = parseAnsi('one\ntwo');
    expect(lines.map((line) => line.map((seg) => seg.text).join(''))).toEqual(['one', 'two']);
    expect(lines[0][0].style).toEqual(plainStyle());
  });

  it('splits segments on basic foreground and bright background colors', () => {
    const [line] = parseAnsi(`${ESC}[31mred${ESC}[0m plain ${ESC}[102mgreen-bg`);
    expect(line.map((seg) => seg.text)).toEqual(['red', ' plain ', 'green-bg']);
    expect(line[0].style.fg).toBe('var(--ansi-1)');
    expect(line[1].style.fg).toBeNull();
    expect(line[2].style.bg).toBe('var(--ansi-10)');
  });

  it('keeps bold, dim, italic and underline until reset codes', () => {
    const [line] = parseAnsi(`${ESC}[1;3;4mA${ESC}[22;23;24mB`);
    expect(line[0].style).toMatchObject({ bold: true, italic: true, underline: true, dim: false });
    expect(line[1].style).toMatchObject({ bold: false, italic: false, underline: false });
  });

  it('carries style across newlines', () => {
    const lines = parseAnsi(`${ESC}[32mstart\nstill green${ESC}[m\nback`);
    expect(lines[1][0].style.fg).toBe('var(--ansi-2)');
    expect(lines[2][0].style.fg).toBeNull();
  });

  it('drops non-SGR escape sequences and CR before LF', () => {
    const [line] = parseAnsi(`${ESC}[2Kdone\r`);
    expect(line.map((seg) => seg.text).join('')).toBe('done');
  });
});

describe('applySgr', () => {
  it('reads 256-color and truecolor values', () => {
    expect(applySgr(plainStyle(), '38;5;196').fg).toBe('rgb(255, 0, 0)');
    expect(applySgr(plainStyle(), '48;2;10;20;30').bg).toBe('rgb(10, 20, 30)');
  });

  it('resets everything on an empty SGR', () => {
    const styled = applySgr(plainStyle(), '1;31');
    expect(applySgr(styled, '')).toEqual(plainStyle());
  });
});

describe('color256', () => {
  it('maps the basic, cube and gray ranges', () => {
    expect(color256(9)).toBe('var(--ansi-9)');
    expect(color256(16)).toBe('rgb(0, 0, 0)');
    expect(color256(231)).toBe('rgb(255, 255, 255)');
    expect(color256(232)).toBe('rgb(8, 8, 8)');
  });
});

describe('stripAnsi', () => {
  it('removes color codes and CR before LF', () => {
    expect(stripAnsi(`${ESC}[1mbold${ESC}[0m\r\nnext`)).toBe('bold\nnext');
  });
});

describe('splitMatches', () => {
  it('marks case-insensitive matches inside styled segments', () => {
    const [line] = parseAnsi(`${ESC}[31mError ok error${ESC}[0m`);
    const pieces = splitMatches(line, 'error');
    expect(pieces.map((piece) => [piece.text, piece.match])).toEqual([
      ['Error', true],
      [' ok ', false],
      ['error', true],
    ]);
    expect(pieces[0].style.fg).toBe('var(--ansi-1)');
  });

  it('returns the whole line unmarked for an empty query', () => {
    const [line] = parseAnsi('abc');
    expect(splitMatches(line, '')).toEqual([{ text: 'abc', style: plainStyle(), match: false }]);
  });
});
