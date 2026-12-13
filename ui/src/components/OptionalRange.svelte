<script lang="ts">
  import Checkbox from './Checkbox.svelte';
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
    startValue?: number;
    format?: (value: number) => string;
  }

  // ============================
  // Helpers
  // ============================

  let {
    id,
    label,
    value = $bindable(null),
    min,
    max,
    step,
    serverDefault,
    startValue,
    format = String,
  }: Props = $props();

  const fill = $derived(value !== null && max > min ? ((value - min) / (max - min)) * 100 : 0);

  function defaultText(): string {
    return serverDefault ? `Server default: ${serverDefault}` : 'Server default';
  }

  // ============================
  // Main logic
  // ============================

  function toggle(on: boolean): void {
    value = on ? (startValue ?? min) : null;
  }

  function onSlide(event: Event): void {
    value = Number((event.currentTarget as HTMLInputElement).value);
  }
</script>

<div class="optional">
  <Checkbox {id} checked={value !== null} onchange={toggle}>{label}</Checkbox>
  {#if value === null}
    <p class="muted">{defaultText()}</p>
  {:else}
    <div class="slide">
      <input
        class="range"
        type="range"
        {min}
        {max}
        {step}
        {value}
        aria-label={label}
        oninput={onSlide}
        style:--fill="{fill}%"
      />
      <output class="value">{format(value)}</output>
    </div>
  {/if}
</div>

<style>
  .optional {
    display: grid;
    gap: var(--sp-2);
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
    accent-color: var(--brand);
  }

  .value {
    min-width: 96px;
    text-align: right;
    font-family: var(--mono);
    font-size: var(--fs-sm);
    font-variant-numeric: tabular-nums;
  }
</style>
