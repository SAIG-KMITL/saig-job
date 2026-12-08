<script lang="ts">
  interface Props {
    value?: number;
    min?: number;
    max?: number;
    step?: number;
    id?: string;
    label?: string;
    disabled?: boolean;
  }

  let { value = $bindable(0), min = 0, max = 100, step = 1, id, label, disabled = false }: Props = $props();
  const fill = $derived(max > min ? ((value - min) / (max - min)) * 100 : 0);
</script>

<input {id} type="range" aria-label={label} {min} {max} {step} {disabled} bind:value style:--fill="{fill}%" />
