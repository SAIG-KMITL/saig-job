import { highlightCode, tagHighlighter } from '@lezer/highlight';
import { loadLanguageSupport, type CodeLanguage } from './codeLanguages';
import { CODE_TAG_TOKENS, tokenClass } from '$lib/styles/codeTheme';

// ============================
// Types
// ============================

export interface CodeSpan {
  text: string;
  cls: string;
}

// ============================
// Config
// ============================

const HIGHLIGHTER = tagHighlighter(CODE_TAG_TOKENS.map(({ tag, token }) => ({ tag, class: tokenClass(token) })));

// ============================
// Helpers
// ============================

function plainLines(code: string): CodeSpan[][] {
  return code.split('\n').map((text) => [{ text, cls: '' }]);
}

function fragmentFor(lines: CodeSpan[][], doc: Document): DocumentFragment {
  const fragment = doc.createDocumentFragment();
  lines.forEach((spans, index) => {
    if (index > 0) fragment.append('\n');
    spans.forEach((span) => {
      if (span.cls === '') fragment.append(span.text);
      else fragment.append(spanElement(span, doc));
    });
  });
  return fragment;
}

function spanElement(span: CodeSpan, doc: Document): HTMLSpanElement {
  const element = doc.createElement('span');
  element.className = span.cls;
  element.textContent = span.text;
  return element;
}

// ============================
// Main logic
// ============================

export async function highlightLines(code: string, language: CodeLanguage): Promise<CodeSpan[][]> {
  const support = await loadLanguageSupport(language);
  if (!support) return plainLines(code);
  const lines: CodeSpan[][] = [[]];
  const putBreak = (): void => {
    lines.push([]);
  };
  const putText = (text: string, cls: string): void => {
    text.split('\n').forEach((part, index) => {
      if (index > 0) putBreak();
      if (part !== '') lines[lines.length - 1].push({ text: part, cls });
    });
  };
  highlightCode(code, support.language.parser.parse(code), HIGHLIGHTER, putText, putBreak);
  return lines;
}

export async function highlightInto(target: HTMLElement, code: string, language: CodeLanguage): Promise<void> {
  target.replaceChildren(fragmentFor(await highlightLines(code, language), target.ownerDocument));
}
