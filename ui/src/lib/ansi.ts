// ============================
// Types
// ============================

export interface AnsiStyle {
  fg: string | null;
  bg: string | null;
  bold: boolean;
  dim: boolean;
  italic: boolean;
  underline: boolean;
}

export interface AnsiSegment {
  text: string;
  style: AnsiStyle;
}

export type AnsiLine = AnsiSegment[];

export interface MatchPiece extends AnsiSegment {
  match: boolean;
}

// ============================
// Config
// ============================

const ESC_SEQUENCE = /\x1b\[([0-9;]*)([A-Za-z])/g;
const ANY_ESC_SEQUENCE = /\x1b\[[0-9;]*[A-Za-z]/g;
const SGR_FINAL = 'm';
const COLOR_256 = 5;
const COLOR_RGB = 2;
const CUBE_STEPS = [0, 95, 135, 175, 215, 255];
const GRAY_BASE = 8;
const GRAY_STEP = 10;
const ANSI_COLORS = [
  'black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
  'gray', 'salmon', 'lightgreen', 'gold', 'cornflowerblue', 'violet', 'paleturquoise', 'ghostwhite',
];
const BASIC_COUNT = 8;
const FG_BASE = 30;
const FG_BRIGHT_BASE = 90;
const BG_BASE = 40;
const BG_BRIGHT_BASE = 100;
const EXTENDED_FG = 38;
const EXTENDED_BG = 48;
const FG_DEFAULT = 39;
const BG_DEFAULT = 49;
const CUBE_SIZE = 6;
const CUBE_OFFSET = 16;
const GRAY_OFFSET = 232;
const BRIGHT_OFFSET = 8;
const RESET = 0;
const BOLD_ON = 1;
const DIM_ON = 2;
const ITALIC_ON = 3;
const UNDERLINE_ON = 4;
const BOLD_DIM_OFF = 22;
const ITALIC_OFF = 23;
const UNDERLINE_OFF = 24;

// ============================
// Helpers
// ============================

export function plainStyle(): AnsiStyle {
  return { fg: null, bg: null, bold: false, dim: false, italic: false, underline: false };
}

function cubeColor(index: number): string {
  const n = index - CUBE_OFFSET;
  const r = CUBE_STEPS[Math.floor(n / (CUBE_SIZE * CUBE_SIZE)) % CUBE_SIZE];
  const g = CUBE_STEPS[Math.floor(n / CUBE_SIZE) % CUBE_SIZE];
  const b = CUBE_STEPS[n % CUBE_SIZE];
  return `rgb(${r}, ${g}, ${b})`;
}

function grayColor(index: number): string {
  const level = GRAY_BASE + (index - GRAY_OFFSET) * GRAY_STEP;
  return `rgb(${level}, ${level}, ${level})`;
}

export function color256(index: number): string {
  if (index < ANSI_COLORS.length) return ANSI_COLORS[index];
  if (index < GRAY_OFFSET) return cubeColor(index);
  return grayColor(index);
}

export function basicColor(code: number, base: number, bright: number): string {
  const index = code >= bright ? code - bright + BRIGHT_OFFSET : code - base;
  return ANSI_COLORS[index];
}

export function stripAnsi(text: string): string {
  return text.replace(ANY_ESC_SEQUENCE, '').replace(/\r(?=\n)/g, '');
}

interface ExtendedColor {
  color: string | null;
  next: number;
}

function readExtended(params: number[], at: number): ExtendedColor {
  const mode = params[at + 1];
  if (mode === COLOR_256) return { color: color256(params[at + 2] ?? 0), next: at + 3 };
  if (mode === COLOR_RGB) {
    const [r, g, b] = params.slice(at + 2, at + 5);
    return { color: `rgb(${r ?? 0}, ${g ?? 0}, ${b ?? 0})`, next: at + 5 };
  }
  return { color: null, next: at + 1 };
}

export function applyCode(style: AnsiStyle, params: number[], at: number): { style: AnsiStyle; next: number } {
  const code = params[at];
  const simple = applySimple(style, code);
  if (simple) return { style: simple, next: at + 1 };
  if (code === EXTENDED_FG || code === EXTENDED_BG) {
    const ext = readExtended(params, at);
    const key = code === EXTENDED_FG ? 'fg' : 'bg';
    return { style: { ...style, [key]: ext.color }, next: ext.next };
  }
  return { style, next: at + 1 };
}

function applySimple(style: AnsiStyle, code: number): AnsiStyle | null {
  if (code === RESET) return plainStyle();
  if (code === BOLD_ON) return { ...style, bold: true };
  if (code === DIM_ON) return { ...style, dim: true };
  if (code === ITALIC_ON) return { ...style, italic: true };
  if (code === UNDERLINE_ON) return { ...style, underline: true };
  if (code === BOLD_DIM_OFF) return { ...style, bold: false, dim: false };
  if (code === ITALIC_OFF) return { ...style, italic: false };
  if (code === UNDERLINE_OFF) return { ...style, underline: false };
  if (code === FG_DEFAULT) return { ...style, fg: null };
  if (code === BG_DEFAULT) return { ...style, bg: null };
  if (isBasicFg(code)) return { ...style, fg: basicColor(code, FG_BASE, FG_BRIGHT_BASE) };
  if (isBasicBg(code)) return { ...style, bg: basicColor(code, BG_BASE, BG_BRIGHT_BASE) };
  return null;
}

function isBasicFg(code: number): boolean {
  return (code >= FG_BASE && code < FG_BASE + BASIC_COUNT) || (code >= FG_BRIGHT_BASE && code < FG_BRIGHT_BASE + BRIGHT_OFFSET);
}

function isBasicBg(code: number): boolean {
  return (code >= BG_BASE && code < BG_BASE + BASIC_COUNT) || (code >= BG_BRIGHT_BASE && code < BG_BRIGHT_BASE + BRIGHT_OFFSET);
}

export function applySgr(style: AnsiStyle, paramText: string): AnsiStyle {
  const params = paramText === '' ? [RESET] : paramText.split(';').map((part) => Number(part || 0));
  let current = style;
  let at = 0;
  while (at < params.length) {
    const step = applyCode(current, params, at);
    current = step.style;
    at = step.next;
  }
  return current;
}

// ============================
// Main logic
// ============================

function pushText(line: AnsiLine, text: string, style: AnsiStyle): void {
  if (text === '') return;
  const last = line[line.length - 1];
  if (last && sameStyle(last.style, style)) last.text += text;
  else line.push({ text, style: { ...style } });
}

function sameStyle(a: AnsiStyle, b: AnsiStyle): boolean {
  return a.fg === b.fg && a.bg === b.bg && a.bold === b.bold && a.dim === b.dim && a.italic === b.italic && a.underline === b.underline;
}

function parseChunk(chunk: string, line: AnsiLine, style: AnsiStyle): AnsiStyle {
  let current = style;
  let cursor = 0;
  for (const match of chunk.matchAll(ESC_SEQUENCE)) {
    pushText(line, chunk.slice(cursor, match.index), current);
    if (match[2] === SGR_FINAL) current = applySgr(current, match[1]);
    cursor = match.index + match[0].length;
  }
  pushText(line, chunk.slice(cursor), current);
  return current;
}

export function parseAnsi(text: string): AnsiLine[] {
  const lines: AnsiLine[] = [];
  let style = plainStyle();
  for (const raw of text.split('\n')) {
    const line: AnsiLine = [];
    style = parseChunk(raw.replace(/\r$/, ''), line, style);
    lines.push(line);
  }
  return lines;
}

export function splitMatches(line: AnsiLine, query: string): MatchPiece[] {
  const needle = query.toLowerCase();
  const pieces: MatchPiece[] = [];
  for (const segment of line) {
    pieces.push(...splitSegment(segment, needle));
  }
  return pieces;
}

function splitSegment(segment: AnsiSegment, needle: string): MatchPiece[] {
  if (needle === '') return [{ ...segment, match: false }];
  const haystack = segment.text.toLowerCase();
  const pieces: MatchPiece[] = [];
  let cursor = 0;
  let found = haystack.indexOf(needle);
  while (found !== -1) {
    if (found > cursor) pieces.push({ text: segment.text.slice(cursor, found), style: segment.style, match: false });
    pieces.push({ text: segment.text.slice(found, found + needle.length), style: segment.style, match: true });
    cursor = found + needle.length;
    found = haystack.indexOf(needle, cursor);
  }
  if (cursor < segment.text.length) pieces.push({ text: segment.text.slice(cursor), style: segment.style, match: false });
  return pieces;
}
