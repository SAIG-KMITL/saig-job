<script lang="ts">
  // ============================
  // Types
  // ============================

  interface Props {
    id: string;
    label: string;
    value?: number | null;
    min: number;
    max: number;
    step: number;
    serverDefault?: string;
    format?: (value: number) => string;
  }

  // ============================
  // Helpers
  // ============================

  let { id, label, value = $bindable(null), min, max, step, serverDefault, format = String }: Props = $props();

  function defaultText(): string {
    return serverDefault ? `Server default: ${serverDefault}` : 'Server default';
  }

  // ============================
  // Main logic
  // ============================

  function toggle(on: boolean): void {
    value = on ? min : null;
  }

  function onSlide(event: Event): void {
    value = Number((event.currentTarget as HTMLInputElement).value);
  }
</script>

<div class="optional">
  <label class="toggle" for={id}>
    <input {id} type="checkbox" checked={value !== null} onchange={(event) => toggle(event.currentTarget.checked)} />
    <span>{label}</span>
  </label>
  {#if value === null}
    <p class="muted">{defaultText()}</p>
  {:else}
    <div class="slide">
      <input class="range" type="range" {min} {max} {step} {value} aria-label={label} oninput={onSlide} />
      <output class="value">{format(value)}</output>
    </div>
  {/if}
</div>

<style>
  .optional {
    display: grid;
    gap: var(--sp-2);
  }

  .toggle {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    font-size: var(--fs-sm);
    font-weight: 600;
    cursor: pointer;
    justify-self: start;
  }

  .toggle input {
    accent-color: var(--accent);
  }

  .muted {
    margin: 0;
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }

  .slide {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
  }

  .range {
    flex: 1;
    min-width: 0;
    accent-color: var(--accent);
  }

  .value {
    min-width: 96px;
    text-align: right;
    font-family: var(--mono);
    font-size: var(--fs-sm);
    font-variant-numeric: tabular-nums;
  }
</style>
