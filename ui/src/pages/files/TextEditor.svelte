<script lang="ts">
  // ============================
  // Types
  // ============================
  interface Props {
    value?: string;
    language: string;
    readonly?: boolean;
    onSave: () => void;
  }

  // ============================
  // State
  // ============================
  let { value = $bindable(''), language, readonly = false, onSave }: Props = $props();

  // ============================
  // Helpers
  // ============================
  function onKeydown(event: KeyboardEvent): void {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
      event.preventDefault();
      onSave();
    }
  }
</script>

<textarea class="editor" bind:value spellcheck="false" {readonly} data-language={language} aria-label="File contents" onkeydown={onKeydown}></textarea>

<style>
  .editor {
    width: 100%; height: 100%; min-height: 0; resize: none; box-sizing: border-box; padding: var(--sp-3);
    border: 0; outline: none; background: var(--term-bg); color: var(--text); font-family: var(--mono); font-size: var(--fs-md); line-height: var(--lh); tab-size: 4;
  }
  .editor:focus-visible { box-shadow: inset var(--focus); }
</style>
