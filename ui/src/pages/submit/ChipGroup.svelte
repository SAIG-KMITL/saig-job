<script lang="ts" module>
  export interface ChipOption {
    value: string;
    label: string;
    disabled?: boolean;
  }
</script>

<script lang="ts">
  // ============================
  // Config
  // ============================

  const STEP_BY_KEY: Record<string, number> = {
    ArrowRight: 1,
    ArrowDown: 1,
    ArrowLeft: -1,
    ArrowUp: -1,
  };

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

  // ============================
  // Helpers
  // ============================

  function enabledOptions(): ChipOption[] {
    return options.filter((option) => !option.disabled);
  }

  // ============================
  // Main logic
  // ============================

  function moveSelection(event: KeyboardEvent): void {
    const step = STEP_BY_KEY[event.key];
    if (step === undefined) return;
    event.preventDefault();
    const enabled = enabledOptions();
    const index = enabled.findIndex((option) => option.value === selected);
    const next = enabled[(index + step + enabled.length) % enabled.length];
    if (!next) return;
    onselect(next.value);
    if (event.currentTarget instanceof HTMLElement) focusChip(event.currentTarget, next.value);
  }

  function focusChip(from: HTMLElement, value: string): void {
    from.closest<HTMLElement>('[role="radiogroup"]')?.querySelector<HTMLElement>(`[data-value="${value}"]`)?.focus();
  }
</script>

<div class="chips" role="radiogroup" aria-label={label}>
  {#each options as option (option.value)}
    <button
      type="button"
      role="radio"
      data-value={option.value}
      class="chip"
      class:on={option.value === selected}
      aria-checked={option.value === selected}
      tabindex={option.value === selected ? 0 : -1}
      disabled={option.disabled}
      onclick={() => onselect(option.value)}
      onkeydown={moveSelection}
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
    height: 32px;
    padding: 0 14px;
    border-radius: var(--r-pill);
    border: 1.5px solid var(--brand-strong);
    background: transparent;
    color: var(--brand-strong);
    font-size: var(--fs-sm);
    font-weight: 600;
    cursor: pointer;
    transition: background-color var(--t-fast) var(--ease-out);
  }

  .chip:hover:not(:disabled):not(.on) {
    background: var(--brand-wash);
  }

  .chip.on {
    background: var(--brand-strong);
    color: var(--accent-fg);
  }

  .chip:disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }

  .chip:focus-visible {
    outline: none;
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
