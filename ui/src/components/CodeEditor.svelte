<script lang="ts">
  import { untrack } from 'svelte';
  import { basicSetup, EditorView } from 'codemirror';
  import { Compartment, EditorState, type Extension } from '@codemirror/state';
  import { keymap } from '@codemirror/view';
  import { codeExtensions } from '$lib/styles/codeTheme';
  import { loadLanguageSupport, type CodeLanguage } from '$lib/utils/codeLanguages';

  // ============================
  // Types
  // ============================

  interface Props {
    value?: string;
    language?: CodeLanguage;
    readonly?: boolean;
    onchange?: (text: string) => void;
    onSave?: (text: string) => void;
  }

  // ============================
  // Helpers
  // ============================

  // ============================
  // Main logic
  // ============================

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
        codeExtensions(),
        saveKeymap(),
        listener(),
        languageSlot.of([]),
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
    const target = view;
    const name = language;
    if (!target) return;
    let stale = false;
    void loadLanguageSupport(name).then((support) => {
      if (!stale) target.dispatch({ effects: languageSlot.reconfigure(support?.extension ?? []) });
    });
    return () => {
      stale = true;
    };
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
    border: 1.5px solid var(--brand-line);
    border-radius: var(--r-input);
  }

  .code-editor:focus-within {
    border-color: var(--brand);
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }

  .code-editor :global(.cm-editor) {
    height: 100%;
  }

  .code-editor :global(.cm-content:focus-visible) {
    box-shadow: none;
    border-radius: 0;
  }
</style>
