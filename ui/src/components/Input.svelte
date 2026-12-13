<script lang="ts">
  import { focusOnMount } from '$lib/utils/focus';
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
    height: 44px;
    padding: 0 var(--sp-4);
    width: 100%;
    background: var(--panel);
    color: var(--text);
    border: 1.5px solid var(--brand-line);
    border-radius: var(--r-input);
  }
  .input::placeholder {
    color: var(--text-muted);
  }
  .input:focus-visible {
    border-color: var(--brand);
    box-shadow: 0 0 0 3px var(--brand-subtle);
    outline: none;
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
