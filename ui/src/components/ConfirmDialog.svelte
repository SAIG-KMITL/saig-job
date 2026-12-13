<script lang="ts">
  import Button from './Button.svelte';
  import Modal from './Modal.svelte';

  interface Props {
    open?: boolean;
    title: string;
    message: string;
    confirmLabel?: string;
    danger?: boolean;
    onconfirm: () => void;
    oncancel?: () => void;
  }

  let {
    open = $bindable(false),
    title,
    message,
    confirmLabel = 'Confirm',
    danger = false,
    onconfirm,
    oncancel,
  }: Props = $props();

  function confirm(): void {
    open = false;
    onconfirm();
  }

  function cancel(): void {
    open = false;
    oncancel?.();
  }
</script>

<Modal bind:open {title} onclose={cancel}>
  <p class="message">{message}</p>
  {#snippet footer()}
    <Button onclick={cancel}>Cancel</Button>
    <Button variant={danger ? 'danger' : 'primary'} filled={danger} onclick={confirm}>{confirmLabel}</Button>
  {/snippet}
</Modal>

<style>
  .message {
    margin: 0;
    color: var(--text-muted);
  }
</style>
