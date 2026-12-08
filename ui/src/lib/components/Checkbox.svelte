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
    appearance: none;
    width: 18px;
    height: 18px;
    margin: 0;
    border: 1.5px solid var(--brand-line);
    border-radius: 5px;
    background: var(--panel);
    display: grid;
    place-content: center;
    cursor: inherit;
  }
  input:checked {
    background: var(--brand-strong);
    border-color: var(--brand-strong);
    box-shadow: inset 0 0 0 4px var(--panel);
  }
  input:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
