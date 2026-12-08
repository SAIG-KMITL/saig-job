<script lang="ts" module>
  export interface ChipOption {
    value: string;
    label: string;
    disabled?: boolean;
  }
</script>

<script lang="ts">
  // ============================
  // Types
  // ============================

  interface Props {
    label: string;
    options: ChipOption[];
    selected: string;
    onselect: (value: string) => void;
  }

  let { label, options, selected, onselect }: Props = $props();
</script>

<div class="chips" role="group" aria-label={label}>
  {#each options as option (option.value)}
    <button
      type="button"
      class="chip"
      class:on={option.value === selected}
      aria-pressed={option.value === selected}
      disabled={option.disabled}
      onclick={() => onselect(option.value)}
    >
      {option.label}
    </button>
  {/each}
</div>

<style>
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }

  .chip {
    height: 30px;
    padding: 0 var(--sp-3);
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--text);
    font-size: var(--fs-sm);
    font-weight: 600;
    cursor: pointer;
    transition: border-color var(--dur) var(--ease);
  }

  .chip:hover:not(:disabled) {
    border-color: var(--border-strong);
  }

  .chip.on {
    background: var(--accent-soft);
    border-color: var(--accent);
    color: var(--accent);
  }

  .chip:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .chip:focus-visible {
    outline: none;
    box-shadow: var(--focus);
  }
</style>
