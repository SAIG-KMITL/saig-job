import { json } from '@codemirror/lang-json';
import { markdown } from '@codemirror/lang-markdown';
import { python } from '@codemirror/lang-python';
import { yaml } from '@codemirror/lang-yaml';
import type { LanguageSupport } from '@codemirror/language';

// ============================
// Types
// ============================

export type CodeLanguage = 'yaml' | 'python' | 'markdown' | 'json' | 'text';

// ============================
// Config
// ============================

const SUPPORT: Record<CodeLanguage, () => LanguageSupport | null> = {
  yaml: () => yaml(),
  python: () => python(),
  markdown: () => markdown(),
  json: () => json(),
  text: () => null,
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

export function languageSupport(language: CodeLanguage): LanguageSupport | null {
  return SUPPORT[language]();
}
