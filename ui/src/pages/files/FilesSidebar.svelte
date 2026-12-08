<script lang="ts">
  import Pin from '~icons/material-symbols/keep-outline';
  import X from '~icons/material-symbols/close';
  import IconButton from '$lib/components/IconButton.svelte';
  import type { FilesModel } from './model.svelte';
  import { baseName, filesHref } from './paths';
  import TreeNode from './TreeNode.svelte';

  // ============================
  // Types
  // ============================
  interface Props {
    model: FilesModel;
  }

  // ============================
  // State
  // ============================
  let { model }: Props = $props();
</script>

<aside class="side" aria-label="Places">
  <section>
    <h2 class="heading">Places</h2>
    <ul class="tree" role="tree">
      <TreeNode path={model.home} name="Home" depth={0} current={model.path} />
      <TreeNode path={model.jobsRoot} name="Jobs" depth={0} current={model.path} />
    </ul>
  </section>
  <section>
    <div class="head">
      <h2 class="heading">Pinned</h2>
      <IconButton label="Pin current folder" icon={Pin} size={16} onclick={() => model.pinCurrent()} />
    </div>
    <ul class="pins">
      {#each model.pins as pin (pin)}
        <li class="pin">
          <a href="#{filesHref(pin)}" title={pin}>{baseName(pin) || pin}</a>
          <IconButton label="Unpin {pin}" icon={X} size={14} onclick={() => model.unpin(pin)} />
        </li>
      {:else}
        <li class="hint">Nothing pinned yet</li>
      {/each}
    </ul>
  </section>
</aside>

<style>
  .side {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    min-height: 0;
    overflow: auto;
    padding: var(--sp-3);
    background: var(--panel);
    border-right: 1px solid var(--brand-line);
  }
  section {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
  }
  .heading {
    margin: 0;
    font-size: var(--fs-sm);
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .pin {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-2);
    min-height: 28px;
    padding-left: var(--sp-2);
  }
  .pin a {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: var(--text);
    font-size: var(--fs-sm);
    text-decoration: none;
  }
  .pin a:hover {
    color: var(--brand);
  }
  .hint {
    color: var(--text-muted);
    font-size: var(--fs-sm);
    padding-left: var(--sp-2);
  }
</style>
