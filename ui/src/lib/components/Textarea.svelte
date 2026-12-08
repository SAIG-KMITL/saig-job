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
    background: var(--brand-wash);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-input);
    line-height: var(--lh);
  }
  .textarea::placeholder {
    color: var(--text-muted);
  }
  .textarea:hover {
    border-color: var(--brand-line);
  }
  .textarea:focus-visible {
    border-color: var(--brand);
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .textarea.invalid {
    border-color: var(--bad);
  }
  .mono {
    font-family: var(--mono);
    font-size: var(--fs-sm);
  }
</style>
