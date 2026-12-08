<script lang="ts">
  let { compact = false }: { compact?: boolean } = $props();
</script>

<span class="logo">
  <span class="mark" aria-hidden="true"></span>
  {#if !compact}<span class="name">saig-job</span>{/if}
</span>

<style>
  .logo {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    font-weight: 600;
    white-space: nowrap;
  }
  .mark {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    background: var(--accent);
    flex: none;
  }
  .name {
    font-size: var(--fs-md);
  }
</style>
