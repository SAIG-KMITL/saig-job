<script lang="ts">
  import Card from '$lib/components/Card.svelte';
  import Meter from '$lib/components/Meter.svelte';
  import { EMPTY_VALUE, formatDuration } from '$lib/utils/format';
  import type { LimitsReply } from '$lib/api/types';

  interface Props {
    reply: LimitsReply | null;
    vramUsed: number;
  }

  let { reply, vramUsed }: Props = $props();

  const limits = $derived(reply?.limits ?? null);
  const used = $derived(reply?.used ?? null);
</script>

<Card>
  <h2 class="title">Your limits</h2>
  {#if limits && used}
    <div class="items">
      <div class="item">
        <div class="head">
          <span>VRAM</span><span class="num">{vramUsed.toFixed(1)} / {limits.max_vram_gb.toFixed(1)} GB</span>
        </div>
        <Meter value={vramUsed} max={limits.max_vram_gb} />
      </div>
      <div class="item">
        <div class="head"><span>Running</span><span class="num">{used.running} / {limits.max_running}</span></div>
        <Meter value={used.running} max={limits.max_running} unit="" />
      </div>
      <div class="item">
        <div class="head"><span>Queued</span><span class="num">{used.queued} / {limits.max_queued}</span></div>
        <Meter value={used.queued} max={limits.max_queued} unit="" />
      </div>
      <div class="item">
        <div class="head"><span>Max timeout</span><span class="num">{formatDuration(limits.max_timeout_s)}</span></div>
      </div>
    </div>
  {:else}
    <div class="head"><span>{EMPTY_VALUE}</span></div>
  {/if}
</Card>

<style>
  .title {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-md);
    font-weight: 600;
    color: var(--brand-title);
  }
  .items {
    display: grid;
    gap: var(--sp-3);
  }
  .item {
    display: grid;
    gap: 6px;
  }
  .item :global(.track) {
    height: 6px;
  }
  .head {
    display: flex;
    justify-content: space-between;
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .num {
    font-weight: 500;
    color: var(--brand-title);
    font-variant-numeric: tabular-nums;
  }
</style>
