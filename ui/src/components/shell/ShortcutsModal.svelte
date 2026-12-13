<script lang="ts">
  import { SHORTCUT_HELP } from '$lib/app/shortcuts';
  import { ui } from '$lib/stores/ui.svelte';
  import Kbd from '$lib/components/Kbd.svelte';
  import Modal from '$lib/components/Modal.svelte';
</script>

<Modal bind:open={ui.shortcutsOpen} title="Keyboard shortcuts">
  <ul class="list">
    {#each SHORTCUT_HELP as item (item.text)}
      <li class="row">
        <span>{item.text}</span>
        <span class="keys">
          {#each item.keys as key, index (index)}<Kbd>{key}</Kbd>{/each}
        </span>
      </li>
    {/each}
  </ul>
</Modal>

<style>
  .list {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: var(--sp-2);
  }
  .row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--sp-4);
    color: var(--text);
  }
  .keys {
    display: inline-flex;
    gap: var(--sp-1);
  }
</style>
