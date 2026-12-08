<script lang="ts">
  import { focusOnMount } from '$lib/focus';
  interface Props {
    value?: string;
    id?: string;
    type?: 'text' | 'password' | 'search' | 'number';
    placeholder?: string;
    autocomplete?: HTMLInputElement['autocomplete'];
    autofocus?: boolean;
    invalid?: boolean;
    disabled?: boolean;
    mono?: boolean;
    width?: string;
  }

  let {
    value = $bindable(''),
    id,
    type = 'text',
    placeholder,
    autocomplete,
    autofocus = false,
    invalid = false,
    disabled = false,
    mono = false,
    width,
  }: Props = $props();
</script>

<input
  class="input"
  class:invalid
  class:mono
  style:width
  {id}
  {type}
  {placeholder}
  {autocomplete}
  {disabled}
  aria-invalid={invalid}
  use:focusOnMount={autofocus}
  bind:value
/>

<style>
  .input {
    height: 34px;
    padding: 0 var(--sp-3);
    width: 100%;
    background: var(--bg-alt);
    border: 1px solid var(--line);
    border-radius: var(--r-md);
  }
  .input::placeholder {
    color: var(--text-muted);
  }
  .input:hover {
    border-color: var(--line);
  }
  .input:focus-visible {
    border-color: var(--accent);
    box-shadow: var(--focus);
  }
  .input.invalid {
    border-color: var(--bad);
  }
  .input:disabled {
    opacity: 0.5;
  }
  .mono {
    font-family: var(--mono);
    font-size: var(--fs-sm);
  }
</style>
