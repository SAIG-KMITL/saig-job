<script lang="ts">
  interface Props {
    value?: string;
    id?: string;
    rows?: number;
    placeholder?: string;
    invalid?: boolean;
    mono?: boolean;
  }

  let { value = $bindable(''), id, rows = 4, placeholder, invalid = false, mono = true }: Props = $props();
</script>

<textarea class="textarea" class:invalid class:mono {id} {rows} {placeholder} aria-invalid={invalid} bind:value
></textarea>

<style>
  .textarea {
    width: 100%;
    padding: var(--sp-2) var(--sp-3);
    resize: vertical;
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: var(--r-md);
    line-height: var(--lh);
  }
  .textarea::placeholder {
    color: var(--text-faint);
  }
  .textarea:hover {
    border-color: var(--border-strong);
  }
  .textarea:focus-visible {
    border-color: var(--accent);
    box-shadow: var(--focus);
  }
  .textarea.invalid {
    border-color: var(--danger);
  }
  .mono {
    font-family: var(--mono);
    font-size: var(--fs-sm);
  }
</style>
