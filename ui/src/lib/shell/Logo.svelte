<script lang="ts">
  let { compact = false }: { compact?: boolean } = $props();
</script>

{#if compact}
  <img class="mark" src="/brand/favicon.png" alt="SAIG" width="32" height="32" />
{:else}
  <img class="logo" src="/brand/logo.png" srcset="/brand/logo@2x.png 2x" alt="SAIG" height="48" />
{/if}

<style>
  .logo,
  .mark {
    display: block;
    margin: 0 auto;
  }
</style>
