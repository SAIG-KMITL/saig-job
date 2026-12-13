<script lang="ts">
  import { navigate } from '$lib/stores/route.svelte';
  import { formatDuration, formatGb, formatRunDuration, formatTime } from './format';
  import { toYaml } from '$lib/utils/yaml';
  import type { JobRow } from './detail';

  interface Props {
    job: JobRow;
    nowS: number;
  }

  let { job, nowS }: Props = $props();

  const mountsText = $derived(job.mounts.length === 0 ? 'none' : toYaml(job.mounts));
  const envCount = $derived(Object.keys(job.env).length);
</script>

<dl class="details">
  <dt>Owner</dt>
  <dd>{job.owner}</dd>
  <dt>Created</dt>
  <dd>{formatTime(job.submitted_at)}</dd>
  <dt>Started</dt>
  <dd>{formatTime(job.started_at)}</dd>
  <dt>Ended</dt>
  <dd>{formatTime(job.finished_at)}</dd>
  <dt>Duration</dt>
  <dd>{formatRunDuration(job.started_at, job.finished_at, nowS)}</dd>
  <dt>Exit code</dt>
  <dd class="num">{job.exit_code ?? '—'}</dd>
  <dt>VRAM</dt>
  <dd class="num">{formatGb(job.vram)} GB</dd>
  <dt>CPUs</dt>
  <dd class="num">{job.cpus}</dd>
  <dt>Memory</dt>
  <dd class="num">{formatGb(job.mem_gb)} GB</dd>
  <dt>Timeout</dt>
  <dd>{formatDuration(job.timeout_s)}</dd>
  <dt>Working folder</dt>
  <dd><button type="button" class="link" onclick={() => navigate(`/files${job.workdir}`)}>{job.workdir}</button></dd>
  <dt>Environment</dt>
  <dd>{envCount} variable{envCount === 1 ? '' : 's'}</dd>
  <dt>Mounts</dt>
  <dd><pre class="mounts">{mountsText}</pre></dd>
  {#if job.error}
    <dt>Error</dt>
    <dd class="error">{job.error}</dd>
  {/if}
</dl>

<style>
  .details {
    display: grid;
    grid-template-columns: max-content 1fr;
    gap: var(--sp-2) var(--sp-5);
    margin: 0;
    font-size: var(--fs-md);
  }
  dt {
    color: var(--text-muted);
  }
  dd {
    margin: 0;
    min-width: 0;
    overflow-wrap: anywhere;
  }
  .num {
    font-variant-numeric: tabular-nums;
  }
  .link {
    padding: 0;
    border: 0;
    background: none;
    color: var(--brand);
    font: inherit;
    text-align: left;
  }
  .link:hover {
    text-decoration: underline;
  }
  .link:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
    border-radius: var(--r-item);
  }
  .mounts {
    margin: 0;
    font-family: var(--mono);
    font-size: var(--fs-sm);
    white-space: pre-wrap;
  }
  .error {
    color: var(--bad);
  }
</style>
