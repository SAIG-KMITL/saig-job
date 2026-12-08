<script lang="ts">
  import Button from '$lib/components/Button.svelte';
  import Input from '$lib/components/Input.svelte';
  import Modal from '$lib/components/Modal.svelte';
  import type { PromptRequest } from './model.svelte';

  // ============================
  // Types
  // ============================
  interface Props {
    request: PromptRequest | null;
    onclose: () => void;
  }

  // ============================
  // State
  // ============================
  let { request, onclose }: Props = $props();
  let value = $state('');

  // ============================
  // Main logic
  // ============================
  $effect(() => {
    value = request?.initial ?? '';
  });

  function submit(): void {
    const name = value.trim();
    if (!request || name === '') return;
    void request.run(name);
  }

  function onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Enter') submit();
  }
</script>

<Modal open={request !== null} title={request?.title ?? ''} {onclose}>
  <div class="body" onkeydown={onKeydown} role="presentation">
    <Input bind:value id="prompt-name" autofocus width="100%" />
    <label class="label" for="prompt-name">{request?.label ?? ''}</label>
  </div>
  {#snippet footer()}
    <Button variant="secondary" onclick={onclose}>Cancel</Button>
    <Button variant="primary" disabled={value.trim() === ''} onclick={submit}>{request?.confirmLabel ?? 'OK'}</Button>
  {/snippet}
</Modal>

<style>
  .body {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .label {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
</style>
