import { HighlightStyle, syntaxHighlighting } from '@codemirror/language';
import type { Extension } from '@codemirror/state';
import { EditorView } from '@codemirror/view';
import { tags as t, type Tag } from '@lezer/highlight';

// ============================
// Types
// ============================

export type CodeToken = 'keyword' | 'string' | 'number' | 'comment' | 'function' | 'type' | 'punct' | 'attr';

// ============================
// Config
// ============================

export const CODE_TAG_TOKENS: { tag: Tag | readonly Tag[]; token: CodeToken }[] = [
  { tag: [t.keyword, t.modifier], token: 'keyword' },
  { tag: [t.string, t.special(t.string)], token: 'string' },
  { tag: [t.number, t.atom], token: 'number' },
  { tag: [t.comment, t.lineComment, t.blockComment], token: 'comment' },
  { tag: [t.function(t.variableName), t.function(t.propertyName)], token: 'function' },
  { tag: [t.typeName, t.className, t.namespace], token: 'type' },
  { tag: [t.punctuation, t.bracket, t.separator], token: 'punct' },
  { tag: [t.attributeName, t.propertyName], token: 'attr' },
];

const EDITOR_THEME = EditorView.theme({
  '&': { height: '100%', color: 'var(--text)', backgroundColor: 'var(--surface-2)', fontSize: 'var(--fs-md)' },
  '.cm-content': { fontFamily: 'var(--mono)', caretColor: 'var(--accent)' },
  '&.cm-focused': { outline: 'none', boxShadow: 'var(--focus)' },
  '.cm-gutters': {
    backgroundColor: 'var(--surface-2)',
    color: 'var(--text-faint)',
    borderRight: '1px solid var(--border)',
  },
  '.cm-activeLine, .cm-activeLineGutter': { backgroundColor: 'var(--accent-soft)' },
  '.cm-selectionBackground, &.cm-focused .cm-selectionBackground': { backgroundColor: 'var(--accent-soft)' },
  '.cm-cursor': { borderLeftColor: 'var(--accent)' },
  '.cm-scroller': { fontFamily: 'var(--mono)', lineHeight: 'var(--lh)' },
});

// ============================
// Helpers
// ============================

export function tokenClass(token: CodeToken): string {
  return `tok-${token}`;
}

// ============================
// Entry point
// ============================

const HIGHLIGHT_STYLE = HighlightStyle.define(
  CODE_TAG_TOKENS.map(({ tag, token }) => ({ tag, color: `var(--code-${token})` })),
);

export function codeExtensions(): Extension[] {
  return [EDITOR_THEME, syntaxHighlighting(HIGHLIGHT_STYLE)];
}
