<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    checked?: boolean;
    indeterminate?: boolean;
    id?: string;
    disabled?: boolean;
    children?: Snippet;
    onchange?: (checked: boolean) => void;
  }

  let {
    checked = $bindable(false),
    indeterminate = $bindable(false),
    id,
    disabled = false,
    children,
    onchange,
  }: Props = $props();
</script>

<label class="check" class:disabled>
  <span class="box">
    <input {id} type="checkbox" {disabled} bind:checked bind:indeterminate onchange={() => onchange?.(checked)} />
    <svg class="mark" viewBox="0 0 20 20" aria-hidden="true">
      <path class="tick" pathLength="1" d="M5.5 10.5 8.5 13.5 14.5 7" />
      <path class="dash" pathLength="1" d="M5.5 10h9" />
    </svg>
  </span>
  {#if children}<span>{@render children()}</span>{/if}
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
  .box {
    position: relative;
    display: inline-block;
    width: 20px;
    height: 20px;
    flex: none;
  }
  input {
    appearance: none;
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    margin: 0;
    border: 1.5px solid var(--brand-line);
    border-radius: 6px;
    background: var(--panel);
    cursor: inherit;
    transition:
      background-color var(--t-fast),
      border-color var(--t-fast),
      box-shadow var(--t-fast);
  }
  .check:not(.disabled) input:hover {
    border-color: var(--brand);
  }
  input:checked,
  input:indeterminate {
    background: var(--brand-strong);
    border-color: var(--brand-strong);
  }
  input:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .mark {
    position: absolute;
    inset: 0;
    width: 20px;
    height: 20px;
    pointer-events: none;
  }
  .tick,
  .dash {
    fill: none;
    stroke: var(--accent-fg);
    stroke-width: 2.5;
    stroke-linecap: round;
    stroke-linejoin: round;
    stroke-dasharray: 1;
    stroke-dashoffset: 1;
    transition: stroke-dashoffset 160ms ease-out;
  }
  input:checked ~ .mark .tick {
    stroke-dashoffset: 0;
  }
  input:indeterminate ~ .mark .dash {
    stroke-dashoffset: 0;
  }
</style>
