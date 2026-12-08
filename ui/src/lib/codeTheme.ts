import { HighlightStyle, syntaxHighlighting } from '@codemirror/language';
import type { Extension } from '@codemirror/state';
import { EditorView } from '@codemirror/view';
import { tags as t, type Tag } from '@lezer/highlight';

// ============================
// Types
// ============================

export type CodeToken = 'keyword' | 'string' | 'number' | 'comment' | 'function' | 'type' | 'punct' | 'attr';

interface TokenStyle {
  color: string;
  fontStyle?: string;
}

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

// Dracula palette from https://draculatheme.com/spec, fixed in both app themes.
const DRACULA = {
  background: '#282A36',
  currentLine: '#44475A',
  selection: '#BD93F94D',
  activeLineTint: '#44475A80',
  foreground: '#F8F8F2',
  comment: '#6272A4',
  cyan: '#8BE9FD',
  green: '#50FA7B',
  orange: '#FFB86C',
  pink: '#FF79C6',
  purple: '#BD93F9',
  red: '#FF5555',
  yellow: '#F1FA8C',
} as const;

const EDITOR_TOKEN_STYLE: Record<CodeToken, TokenStyle> = {
  keyword: { color: DRACULA.pink },
  string: { color: DRACULA.yellow },
  number: { color: DRACULA.purple },
  comment: { color: DRACULA.comment },
  function: { color: DRACULA.green },
  type: { color: DRACULA.cyan, fontStyle: 'italic' },
  punct: { color: DRACULA.foreground },
  attr: { color: DRACULA.green },
};

const YAML_KEY_STYLE = { tag: t.definition(t.propertyName), color: DRACULA.cyan };

const EDITOR_THEME = EditorView.theme(
  {
    '&': { height: '100%', color: DRACULA.foreground, backgroundColor: DRACULA.background, fontSize: 'var(--fs-md)' },
    '.cm-content': { fontFamily: 'var(--mono)', caretColor: DRACULA.foreground },
    '&.cm-focused': { outline: 'none' },
    '.cm-gutters': {
      backgroundColor: DRACULA.background,
      color: DRACULA.comment,
      border: 'none',
    },
    '.cm-activeLine, .cm-activeLineGutter': { backgroundColor: DRACULA.activeLineTint },
    // Same selector weight as CodeMirror's built-in dark selection, which is teal.
    '.cm-selectionBackground, &.cm-focused > .cm-scroller > .cm-selectionLayer .cm-selectionBackground': {
      backgroundColor: DRACULA.selection,
    },
    '.cm-content ::selection': { backgroundColor: DRACULA.selection },
    '.cm-cursor': { borderLeftColor: DRACULA.foreground },
    '.cm-scroller': { fontFamily: 'var(--mono)', lineHeight: 'var(--lh)' },
  },
  { dark: true },
);

// ============================
// Helpers
// ============================

export function tokenClass(token: CodeToken): string {
  return `tok-${token}`;
}

// ============================
// Entry point
// ============================

const HIGHLIGHT_STYLE = HighlightStyle.define([
  ...CODE_TAG_TOKENS.map(({ tag, token }) => ({ tag, ...EDITOR_TOKEN_STYLE[token] })),
  YAML_KEY_STYLE,
]);

export function codeExtensions(): Extension[] {
  return [EDITOR_THEME, syntaxHighlighting(HIGHLIGHT_STYLE)];
}
