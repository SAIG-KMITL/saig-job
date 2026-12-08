<script lang="ts">
  import Button from '$lib/components/Button.svelte';
  import Checkbox from '$lib/components/Checkbox.svelte';
  import Modal from '$lib/components/Modal.svelte';
  import type { ConflictAction } from './conflicts';
  import type { ConflictRequest } from './model.svelte';

  // ============================
  // Types
  // ============================
  interface Props {
    request: ConflictRequest | null;
  }

  // ============================
  // State
  // ============================
  let { request }: Props = $props();
  let applyAll = $state(false);

  // ============================
  // Main logic
  // ============================
  function answer(action: ConflictAction): void {
    request?.answer({ action, applyAll });
    applyAll = false;
  }
</script>

<Modal open={request !== null} title="Name already exists" onclose={() => answer('skip')}>
  <p class="text">
    <span class="name">{request?.name ?? ''}</span> is already in this folder. What should happen to the new file?
  </p>
  <label class="apply"><Checkbox bind:checked={applyAll}>Apply to all</Checkbox></label>
  {#snippet footer()}
    <Button variant="secondary" onclick={() => answer('skip')}>Skip</Button>
    <Button variant="secondary" onclick={() => answer('keep')}>Keep both</Button>
    <Button variant="danger" onclick={() => answer('replace')}>Replace</Button>
  {/snippet}
</Modal>

<style>
  .text {
    margin: 0 0 var(--sp-3);
    color: var(--text-muted);
  }
  .name {
    color: var(--text);
    font-family: var(--mono);
  }
  .apply {
    font-size: var(--fs-sm);
  }
</style>
