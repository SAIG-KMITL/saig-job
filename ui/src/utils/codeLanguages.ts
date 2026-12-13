import type { LanguageSupport } from '@codemirror/language';

// ============================
// Types
// ============================

export type CodeLanguage = 'yaml' | 'python' | 'markdown' | 'json' | 'text';

type LanguageLoader = () => Promise<LanguageSupport>;

// ============================
// Config
// ============================

const LOADERS: Record<CodeLanguage, LanguageLoader | null> = {
  yaml: () => import('@codemirror/lang-yaml').then((mod) => mod.yaml()),
  python: () => import('@codemirror/lang-python').then((mod) => mod.python()),
  markdown: () => import('@codemirror/lang-markdown').then((mod) => mod.markdown()),
  json: () => import('@codemirror/lang-json').then((mod) => mod.json()),
  text: null,
};

const ALIASES: Record<string, CodeLanguage> = {
  yaml: 'yaml',
  yml: 'yaml',
  python: 'python',
  py: 'python',
  markdown: 'markdown',
  md: 'markdown',
  json: 'json',
};

// ============================
// Main logic
// ============================

export function toCodeLanguage(name: string | null | undefined): CodeLanguage {
  return ALIASES[(name ?? '').toLowerCase()] ?? 'text';
}

export async function loadLanguageSupport(language: CodeLanguage): Promise<LanguageSupport | null> {
  const load = LOADERS[language];
  return load ? load() : null;
}
