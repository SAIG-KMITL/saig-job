<script lang="ts">
  import { untrack } from 'svelte';
  import { basicSetup, EditorView } from 'codemirror';
  import { Compartment, EditorState, type Extension } from '@codemirror/state';
  import { keymap } from '@codemirror/view';
  import { json } from '@codemirror/lang-json';
  import { markdown } from '@codemirror/lang-markdown';
  import { python } from '@codemirror/lang-python';
  import { yaml } from '@codemirror/lang-yaml';

  // ============================
  // Config
  // ============================

  export type CodeLanguage = 'yaml' | 'python' | 'markdown' | 'json' | 'text';

  const LANGUAGES: Record<CodeLanguage, () => Extension> = {
    yaml: () => yaml(),
    python: () => python(),
    markdown: () => markdown(),
    json: () => json(),
    text: () => [],
  };

  const THEME = EditorView.theme({
    '&': { height: '100%', color: 'var(--text)', backgroundColor: 'var(--surface-2)', fontSize: 'var(--fs-md)' },
    '.cm-content': { fontFamily: 'var(--mono)', caretColor: 'var(--accent)' },
    '&.cm-focused': { outline: 'none', boxShadow: 'var(--focus)' },
    '.cm-gutters': { backgroundColor: 'var(--surface-2)', color: 'var(--text-faint)', borderRight: '1px solid var(--border)' },
    '.cm-activeLine, .cm-activeLineGutter': { backgroundColor: 'var(--accent-soft)' },
    '.cm-selectionBackground, &.cm-focused .cm-selectionBackground': { backgroundColor: 'var(--accent-soft)' },
    '.cm-cursor': { borderLeftColor: 'var(--accent)' },
    '.cm-scroller': { fontFamily: 'var(--mono)', lineHeight: 'var(--lh)' },
  });

  // ============================
  // Main logic
  // ============================

  interface Props {
    value?: string;
    language?: CodeLanguage;
    readonly?: boolean;
    onchange?: (text: string) => void;
    onSave?: (text: string) => void;
  }

  let { value = $bindable(''), language = 'text', readonly = false, onchange, onSave }: Props = $props();

  let host = $state<HTMLDivElement | undefined>();
  let view: EditorView | undefined;
  const languageSlot = new Compartment();
  const readonlySlot = new Compartment();

  function saveKeymap(): Extension {
    return keymap.of([
      {
        key: 'Mod-s',
        preventDefault: true,
        run: (target) => {
          onSave?.(target.state.doc.toString());
          return true;
        },
      },
    ]);
  }

  function readonlyExtension(on: boolean): Extension {
    return EditorState.readOnly.of(on);
  }

  function listener(): Extension {
    return EditorView.updateListener.of((update) => {
      if (!update.docChanged) return;
      value = update.state.doc.toString();
      onchange?.(value);
    });
  }

  function createView(parent: HTMLDivElement): EditorView {
    return new EditorView({
      parent,
      doc: value,
      extensions: [
        basicSetup,
        THEME,
        saveKeymap(),
        listener(),
        languageSlot.of(LANGUAGES[language]()),
        readonlySlot.of(readonlyExtension(readonly)),
      ],
    });
  }

  $effect(() => {
    const parent = host;
    if (!parent) return;
    const created = untrack(() => createView(parent));
    view = created;
    return () => {
      created.destroy();
      view = undefined;
    };
  });

  $effect(() => {
    view?.dispatch({ effects: languageSlot.reconfigure(LANGUAGES[language]()) });
  });

  $effect(() => {
    view?.dispatch({ effects: readonlySlot.reconfigure(readonlyExtension(readonly)) });
  });

  $effect(() => {
    if (!view || value === view.state.doc.toString()) return;
    view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: value } });
  });
</script>

<div class="code-editor" bind:this={host}></div>

<style>
  .code-editor {
    height: 100%;
    min-height: 0;
    overflow: hidden;
    border-radius: var(--r-md);
    border: 1px solid var(--border);
  }

  .code-editor :global(.cm-editor) {
    height: 100%;
  }
</style>
