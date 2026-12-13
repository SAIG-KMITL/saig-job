<script lang="ts">
  import { meterLevel, meterRatio } from '$lib/utils/meter';

  interface Props {
    value: number;
    max: number;
    label?: string;
    unit?: string;
  }

  let { value, max, label, unit = 'GB' }: Props = $props();
  const ratio = $derived(meterRatio(value, max));
  const level = $derived(meterLevel(value, max));
</script>

<div class="meter">
  {#if label}<div class="head">
      <span>{label}</span><span class="num">{value.toFixed(1)} / {max.toFixed(1)} {unit}</span>
    </div>{/if}
  <div
    class="track"
    role="meter"
    aria-label={label ?? 'usage'}
    aria-valuemin={0}
    aria-valuemax={max}
    aria-valuenow={value}
  >
    <div class="fill {level}" style:width="{ratio * 100}%"></div>
  </div>
</div>

<style>
  .meter {
    display: grid;
    gap: var(--sp-1);
  }
  .head {
    display: flex;
    justify-content: space-between;
    font-size: var(--fs-sm);
    color: var(--text-caption);
  }
  .head .num {
    font-weight: 500;
    color: var(--brand-title);
  }
  .track {
    height: 8px;
    border-radius: var(--r-pill);
    background: var(--brand-wash);
    overflow: hidden;
  }
  .fill {
    height: 100%;
    transition: width var(--t-slow) var(--ease-in-out);
    background: var(--brand);
  }
  .fill.warn {
    background: var(--warn);
  }
  .fill.danger {
    background: var(--bad);
  }
</style>
