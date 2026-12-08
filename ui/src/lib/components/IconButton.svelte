<script lang="ts">
  import type { IconComponent } from '$lib/types';
  import Icon from './Icon.svelte';

  interface Props {
    label: string;
    icon: IconComponent;
    size?: number;
    active?: boolean;
    onclick?: (event: MouseEvent) => void;
  }

  let { label, icon, size = 18, active = false, onclick }: Props = $props();
</script>

<button class="icon-btn" class:active aria-label={label} title={label} {onclick}>
  <Icon {icon} {size} />
</button>

<style>
  .icon-btn {
    display: inline-grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border: 0;
    border-radius: var(--r-md);
    background: transparent;
    color: var(--text-muted);
  }
  .icon-btn:hover {
    background: var(--surface-2);
    color: var(--text);
  }
  .icon-btn.active {
    background: var(--accent-soft);
    color: var(--accent);
  }
  .icon-btn:focus-visible {
    box-shadow: var(--focus);
  }
</style>
