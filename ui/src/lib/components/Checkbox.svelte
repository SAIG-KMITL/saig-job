<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    checked?: boolean;
    id?: string;
    disabled?: boolean;
    children?: Snippet;
  }

  let { checked = $bindable(false), id, disabled = false, children }: Props = $props();
</script>

<label class="check" class:disabled>
  <input {id} type="checkbox" {disabled} bind:checked />
  <span>{@render children?.()}</span>
</label>

<style>
  .check {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    cursor: pointer;
  }
  .check.disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  input {
    width: 16px;
    height: 16px;
    margin: 0;
    accent-color: var(--accent);
  }
  input:focus-visible {
    box-shadow: var(--focus);
  }
</style>
