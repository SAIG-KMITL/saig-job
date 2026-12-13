<script lang="ts">
  import type { SelectOption } from '$lib/api/types';

  interface Props {
    value?: string;
    id?: string;
    options: SelectOption[];
    invalid?: boolean;
    disabled?: boolean;
  }

  let { value = $bindable(''), id, options, invalid = false, disabled = false }: Props = $props();
</script>

<select class="select" class:invalid {id} {disabled} aria-invalid={invalid} bind:value>
  {#each options as option (option.value)}
    <option value={option.value}>{option.label}</option>
  {/each}
</select>

<style>
  .select {
    height: 44px;
    padding: 0 var(--sp-4);
    width: 100%;
    background: var(--panel);
    color: var(--text);
    border: 1.5px solid var(--brand-line);
    border-radius: var(--r-input);
  }
  .select:focus-visible {
    border-color: var(--brand);
    box-shadow: 0 0 0 3px var(--brand-subtle);
    outline: none;
  }
  .select.invalid {
    border-color: var(--bad);
  }
</style>
