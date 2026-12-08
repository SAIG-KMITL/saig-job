<script lang="ts">
  import CopyButton from './CopyButton.svelte';

  let { text }: { text: string } = $props();
</script>

<div class="code">
  <pre>{text}</pre>
  <div class="copy"><CopyButton {text} label="Copy code" /></div>
</div>

<style>
  .code { position: relative; background: var(--term-bg); border: 1px solid var(--border); border-radius: var(--r-md); }
  pre { margin: 0; padding: var(--sp-3) var(--sp-4); overflow: auto; font-family: var(--mono); font-size: var(--fs-sm); color: #d6dbe5; }
  .copy { position: absolute; top: var(--sp-2); right: var(--sp-2); }
</style>
