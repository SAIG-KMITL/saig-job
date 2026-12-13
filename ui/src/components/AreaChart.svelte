<script lang="ts">
  import {
    CHART_HEIGHT,
    CHART_PAD,
    areaPath,
    linePath,
    nearestPoint,
    scaleX,
    scaleY,
    ticksEvery,
    timeAt,
    yTicks,
    type ChartPoint,
    type Frame,
    type Range,
  } from '$lib/utils/chart';

  // ============================
  // Config
  // ============================
  const DEFAULT_WIDTH = 600;
  const Y_TICK_COUNT = 4;
  const LABEL_GAP = 8;
  const TOOLTIP_OFFSET = 10;

  // ============================
  // Types
  // ============================
  interface Props {
    points: ChartPoint[];
    max: number;
    from: number;
    to: number;
    tickStep: number;
    formatY: (value: number) => string;
    formatX: (t: number) => string;
    label?: string;
  }

  let { points, max, from, to, tickStep, formatY, formatX, label = 'Area chart' }: Props = $props();

  // ============================
  // State
  // ============================
  let width = $state(0);
  let hoverT = $state<number | null>(null);

  // ============================
  // Helpers
  // ============================
  const frame = $derived<Frame>({ width: width || DEFAULT_WIDTH });
  const range = $derived<Range>({ min: from, max: to });
  const plotBottom = CHART_HEIGHT - CHART_PAD.bottom;
  const xTicks = $derived(ticksEvery(range, tickStep));
  const yLabels = $derived(yTicks(max, Y_TICK_COUNT));
  const line = $derived(linePath(points, range, max, frame));
  const area = $derived(areaPath(points, range, max, frame));
  const hovered = $derived(hoverT === null ? null : nearestPoint(points, hoverT));
  const hoverX = $derived(hovered ? scaleX(hovered.t, range, frame) : 0);
  const hoverY = $derived(hovered ? scaleY(hovered.value, max) : 0);
  const totalY = $derived(scaleY(max, max));

  // ============================
  // Main logic
  // ============================
  function onPointerMove(event: PointerEvent): void {
    const box = (event.currentTarget as SVGSVGElement).getBoundingClientRect();
    hoverT = timeAt(event.clientX - box.left, range, frame);
  }

  function onPointerLeave(): void {
    hoverT = null;
  }
</script>

<div class="chart" bind:clientWidth={width}>
  <svg
    width={frame.width}
    height={CHART_HEIGHT}
    role="img"
    aria-label={label}
    onpointermove={onPointerMove}
    onpointerleave={onPointerLeave}
  >
    {#each yLabels as value, index (index)}
      <line
        class="grid"
        x1={CHART_PAD.left}
        x2={frame.width - CHART_PAD.right}
        y1={scaleY(value, max)}
        y2={scaleY(value, max)}
      />
      <text class="tick end" x={CHART_PAD.left - LABEL_GAP} y={scaleY(value, max)}>{formatY(value)}</text>
    {/each}
    <line class="total" x1={CHART_PAD.left} x2={frame.width - CHART_PAD.right} y1={totalY} y2={totalY} />
    {#each xTicks as tick (tick)}
      <text class="tick middle" x={scaleX(tick, range, frame)} y={plotBottom + LABEL_GAP * 2}>{formatX(tick)}</text>
    {/each}
    {#if points.length > 0}
      <path class="fill" d={area} />
      <path class="line" d={line} />
    {/if}
    {#if hovered}
      <line class="cross" x1={hoverX} x2={hoverX} y1={CHART_PAD.top} y2={plotBottom} />
      <circle class="dot" cx={hoverX} cy={hoverY} r="4" />
    {/if}
  </svg>
  {#if hovered}
    <div class="tooltip" style:left="{hoverX + TOOLTIP_OFFSET}px" style:top="{hoverY}px">
      {formatX(hovered.t)} · {formatY(hovered.value)}
    </div>
  {:else if points.length === 0}
    <div class="empty">No data yet</div>
  {/if}
</div>

<style>
  .chart {
    position: relative;
    width: 100%;
  }
  svg {
    display: block;
    overflow: visible;
  }
  .grid {
    stroke: var(--line-grey);
    stroke-width: 1;
  }
  .total {
    stroke: var(--brand-line);
    stroke-width: 1;
    stroke-dasharray: 4 4;
  }
  .cross {
    stroke: var(--brand-line);
    stroke-width: 1;
  }
  .line {
    fill: none;
    stroke: var(--brand);
    stroke-width: 2;
    stroke-linejoin: round;
  }
  .fill {
    fill: color-mix(in srgb, var(--brand) 8%, transparent);
    stroke: none;
  }
  .dot {
    fill: var(--brand);
    stroke: var(--panel);
    stroke-width: 2;
  }
  .tick {
    font-size: var(--fs-sm);
    fill: var(--text-muted);
    font-variant-numeric: tabular-nums;
  }
  .end {
    text-anchor: end;
    dominant-baseline: middle;
  }
  .middle {
    text-anchor: middle;
  }
  .tooltip {
    position: absolute;
    transform: translateY(-50%);
    padding: var(--sp-1) var(--sp-2);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-item);
    background: var(--brand-wash);
    box-shadow: 0 8px 32px oklch(20% 0.1 265 / 0.12);
    font-size: var(--fs-sm);
    white-space: nowrap;
    pointer-events: none;
  }
  .empty {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }
</style>
