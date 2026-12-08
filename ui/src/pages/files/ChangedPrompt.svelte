<script lang="ts">
  import Button from '$lib/components/Button.svelte';
  import Modal from '$lib/components/Modal.svelte';
  import type { ChangedRequest } from './model.svelte';

  // ============================
  // Types
  // ============================
  interface Props {
    request: ChangedRequest | null;
    onclose: () => void;
  }

  // ============================
  // State
  // ============================
  let { request, onclose }: Props = $props();
</script>

<Modal open={request !== null} title="Changed on disk" {onclose}>
  <p class="text">
    This file was changed by someone else after you opened it. Reload it to see their version, or overwrite it with
    yours.
  </p>
  {#snippet footer()}
    <Button variant="secondary" onclick={() => request?.reload()}>Reload</Button>
    <Button variant="danger" onclick={() => request?.overwrite()}>Overwrite</Button>
  {/snippet}
</Modal>

<style>
  .text {
    margin: 0;
    color: var(--text-muted);
  }
</style>
