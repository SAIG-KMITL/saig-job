<script lang="ts">
  let { compact = false }: { compact?: boolean } = $props();
</script>

{#if !compact}<span class="name">saig-job</span>{/if}

<style>
  .name {
    font-size: var(--fs-md);
    font-weight: 600;
    white-space: nowrap;
  }
</style>
