<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import Plus from '~icons/material-symbols/add';
  import { navigate } from '$lib/stores/route.svelte';
  import Button from '$lib/components/Button.svelte';
  import Checkbox from '$lib/components/Checkbox.svelte';
  import Input from '$lib/components/Input.svelte';
  import { STATUS_CHIPS, type StatusChip } from './jobList';

  interface Props {
    q: string;
    chip: StatusChip;
    everyone: boolean;
    showEveryone: boolean;
  }

  let { q = $bindable(''), chip = $bindable('all'), everyone = $bindable(false), showEveryone }: Props = $props();
</script>

<div class="toolbar">
  <div class="left">
    <Input type="search" placeholder="Search id, name, owner" bind:value={q} width="240px" />
    <div class="chips" role="group" aria-label="Filter by status">
      {#each STATUS_CHIPS as option (option.id)}
        <button
          class="chip"
          class:active={chip === option.id}
          aria-pressed={chip === option.id}
          onclick={() => (chip = option.id)}
        >
          {option.label}
        </button>
      {/each}
    </div>
    {#if showEveryone}
      <Checkbox bind:checked={everyone}>Everyone</Checkbox>
    {/if}
  </div>
  <Button variant="primary" onclick={() => navigate('/submit')}>
    <Icon icon={Plus} size={16} /> New job
  </Button>
</div>

<style>
  .toolbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    margin-bottom: var(--sp-4);
  }
  .left {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3);
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1);
  }
  .chip {
    height: 28px;
    padding: 0 var(--sp-3);
    border: 1px solid var(--brand-line);
    border-radius: 999px;
    background: var(--panel);
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }
  .chip:hover {
    color: var(--text);
    border-color: var(--brand-line);
  }
  .chip.active {
    background: var(--brand-wash);
    color: var(--brand);
    border-color: var(--brand);
  }
  .chip:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
