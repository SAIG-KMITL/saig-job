<script lang="ts">
  import Button from '$lib/components/Button.svelte';
  import Card from '$lib/components/Card.svelte';
  import Checkbox from '$lib/components/Checkbox.svelte';
  import CodeBlock from '$lib/components/CodeBlock.svelte';
  import { planRows } from './plan';
  import { specToCommand, type JobSpec } from './spec';

  // ============================
  // Types
  // ============================

  export type PlanStatus = 'idle' | 'checking' | 'ok' | 'error';

  interface Props {
    spec: JobSpec;
    status: PlanStatus;
    error: string;
    queued: number | null;
    followLogs: boolean;
    busy: boolean;
    onsubmit: () => void;
  }

  let { spec, status, error, queued, followLogs = $bindable(), busy, onsubmit }: Props = $props();

  // ============================
  // Helpers
  // ============================

  function queueText(): string {
    if (status !== 'ok' || queued === null) return '';
    return `${queued} queued now. Est. position: ${queued + 1}.`;
  }

  function submitDisabled(): boolean {
    return status === 'error' || busy;
  }
</script>

<Card>
  <div class="plan">
    <h2 class="title">Plan</h2>

    {#if status === 'error'}
      <p class="error" role="alert">{error}</p>
    {:else}
      <dl class="rows">
        {#each planRows(spec) as row (row.label)}
          <dt>{row.label}</dt>
          <dd>{row.value}</dd>
        {/each}
      </dl>
      <p class="queue">{queueText()}</p>
    {/if}

    <h3 class="sub">CLI equivalent</h3>
    <CodeBlock text={specToCommand(spec)} />

    <footer class="foot">
      <Checkbox bind:checked={followLogs}>Follow logs after submit</Checkbox>
      <Button variant="primary" loading={busy} disabled={submitDisabled()} onclick={onsubmit}>Submit</Button>
    </footer>
  </div>
</Card>

<style>
  .plan {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
  }

  .title {
    font-size: var(--fs-lg);
    margin: 0;
  }

  .sub {
    font-size: var(--fs-sm);
    color: var(--text-muted);
    font-weight: 600;
    margin: var(--sp-2) 0 0;
  }

  .rows {
    display: grid;
    grid-template-columns: max-content 1fr;
    gap: var(--sp-1) var(--sp-4);
    margin: 0;
  }

  .rows dt {
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }

  .rows dd {
    margin: 0;
    font-family: var(--mono);
    font-size: var(--fs-sm);
    overflow-wrap: anywhere;
  }

  .queue {
    margin: 0;
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }

  .error {
    margin: 0;
    color: var(--danger);
    overflow-wrap: anywhere;
  }

  .foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    margin-top: var(--sp-2);
    flex-wrap: wrap;
  }
</style>
