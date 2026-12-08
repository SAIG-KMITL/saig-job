<script lang="ts">
  interface Props {
    width?: string;
    height?: string;
  }

  let { width = '100%', height = '14px' }: Props = $props();
</script>

<span class="skeleton" style:width style:height aria-hidden="true"></span>

<style>
  .skeleton {
    display: block;
    border-radius: var(--r-sm);
    background: linear-gradient(90deg, var(--bg-alt), var(--bg-alt), var(--bg-alt));
    background-size: 200% 100%;
  }
</style>
