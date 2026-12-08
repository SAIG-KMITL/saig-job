<script lang="ts">
  import { onMount } from 'svelte';
  import { api } from '$lib/api';
  import { gpuUsage } from '$lib/gpu';
  import type { GpuReply } from '$lib/types';
  import Meter from '$lib/components/Meter.svelte';

  const GPU_POLL_MS = 5000;

  let usage = $state({ used: 0, total: 0 });

  async function refresh(): Promise<void> {
    const reply = await api<GpuReply>('GET', '/gpu').catch(() => null);
    if (reply) usage = gpuUsage(reply);
  }

  onMount(() => {
    void refresh();
    const timer = setInterval(refresh, GPU_POLL_MS);
    return () => clearInterval(timer);
  });
</script>

{#if usage.total > 0}
  <div class="gpu">
    <Meter label="GPU" value={usage.used} max={usage.total} />
  </div>
{/if}

<style>
  .gpu {
    padding: var(--sp-3) var(--sp-3) 0;
  }
</style>
