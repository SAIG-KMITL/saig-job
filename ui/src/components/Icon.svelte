<script lang="ts">
  import type { IconComponent } from '$lib/api/types';

  interface Props {
    icon: IconComponent;
    size?: number;
    label?: string;
    class?: string;
  }

  let { icon: Glyph, size = 16, label, class: className }: Props = $props();
</script>

<Glyph
  width={size}
  height={size}
  class={className}
  role={label ? 'img' : undefined}
  aria-label={label}
  aria-hidden={label ? undefined : 'true'}
/>
