// ============================
// Config
// ============================
export type PreviewKind = 'image' | 'notebook' | 'markdown' | 'text';

const IMAGE_EXTS = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.svg'];
const LANGUAGE_BY_EXT: Record<string, string> = {
  '.py': 'python',
  '.yaml': 'yaml',
  '.yml': 'yaml',
  '.md': 'markdown',
  '.markdown': 'markdown',
};
const PLAIN_LANGUAGE = 'plain';

// ============================
// Main logic
// ============================
export function languageFor(ext: string): string {
  return LANGUAGE_BY_EXT[ext] ?? PLAIN_LANGUAGE;
}

export function previewKindFor(ext: string): PreviewKind {
  if (IMAGE_EXTS.includes(ext)) return 'image';
  if (ext === '.ipynb') return 'notebook';
  if (ext === '.md' || ext === '.markdown') return 'markdown';
  return 'text';
}
