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
    border-radius: var(--r-item);
    background: linear-gradient(90deg, var(--brand-wash) 25%, var(--panel) 50%, var(--brand-wash) 75%);
    background-size: 200% 100%;
    animation: shimmer 1.4s linear infinite;
  }
  @keyframes shimmer {
    from {
      background-position: 100% 0;
    }
    to {
      background-position: -100% 0;
    }
  }
</style>
