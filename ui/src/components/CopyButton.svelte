<script lang="ts">
  import Check from '~icons/material-symbols/check';
  import Copy from '~icons/material-symbols/content-copy-outline';
  import IconButton from './IconButton.svelte';

  const COPIED_MS = 1500;

  let { text, label = 'Copy' }: { text: string; label?: string } = $props();
  let copied = $state(false);

  async function copy(): Promise<void> {
    await navigator.clipboard.writeText(text);
    copied = true;
    setTimeout(() => (copied = false), COPIED_MS);
  }
</script>

<IconButton label={copied ? 'Copied' : label} icon={copied ? Check : Copy} size={16} onclick={copy} />
