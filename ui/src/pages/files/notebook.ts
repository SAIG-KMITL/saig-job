import DOMPurify from 'dompurify';
import { marked } from 'marked';

// ============================
// Config
// ============================
const ANSI_PATTERN = /\u001b\[[0-9;]*m/g;
const IMAGE_MIMES = ['image/png', 'image/jpeg'];

// ============================
// Types
// ============================
export type NbOutput =
  { kind: 'text'; text: string } | { kind: 'error'; text: string } | { kind: 'image'; mime: string; data: string };

export interface NbCell {
  kind: 'markdown' | 'code' | 'raw';
  source: string;
  outputs: NbOutput[];
}

interface RawOutput {
  output_type?: string;
  text?: unknown;
  data?: Record<string, unknown>;
  traceback?: unknown;
}

// ============================
// Helpers
// ============================
export function joinText(value: unknown): string {
  if (Array.isArray(value)) return value.map(String).join('');
  return typeof value === 'string' ? value : '';
}

export function stripAnsi(text: string): string {
  return text.replace(ANSI_PATTERN, '');
}

function imageOutput(data: Record<string, unknown>): NbOutput | null {
  const mime = IMAGE_MIMES.find((type) => type in data);
  if (!mime) return null;
  return { kind: 'image', mime, data: joinText(data[mime]).replace(/\s+/g, '') };
}

function outputOf(raw: RawOutput): NbOutput | null {
  if (raw.output_type === 'stream') return { kind: 'text', text: joinText(raw.text) };
  if (raw.output_type === 'error') return { kind: 'error', text: stripAnsi(joinText(raw.traceback)) };
  const data = raw.data ?? {};
  return (
    imageOutput(data) ??
    (data['text/plain'] !== undefined ? { kind: 'text', text: joinText(data['text/plain']) } : null)
  );
}

// ============================
// Main logic
// ============================
export function parseNotebook(text: string): NbCell[] {
  const nb = JSON.parse(text) as { cells?: Array<{ cell_type?: string; source?: unknown; outputs?: RawOutput[] }> };
  return (nb.cells ?? []).map((cell) => ({
    kind: cellKind(cell.cell_type),
    source: joinText(cell.source),
    outputs: (cell.outputs ?? []).map(outputOf).filter((out): out is NbOutput => out !== null),
  }));
}

export function tryParseNotebook(text: string): { cells: NbCell[]; error: string | null } {
  try {
    return { cells: parseNotebook(text), error: null };
  } catch (err) {
    return { cells: [], error: err instanceof Error ? err.message : String(err) };
  }
}

function cellKind(type: string | undefined): NbCell['kind'] {
  if (type === 'markdown') return 'markdown';
  return type === 'raw' ? 'raw' : 'code';
}

export function renderMarkdown(markdown: string): string {
  return DOMPurify.sanitize(marked.parse(markdown, { async: false }));
}
