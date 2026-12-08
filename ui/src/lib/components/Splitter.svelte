<script lang="ts">
  // ============================
  // Config
  // ============================

  const KEY_STEP_PX = 16;

  // ============================
  // Types
  // ============================

  interface Props {
    label: string;
    onresize: (deltaPx: number) => void;
  }

  // ============================
  // State
  // ============================

  let { label, onresize }: Props = $props();
  let lastX = 0;
  let dragging = $state(false);

  // ============================
  // Helpers
  // ============================

  function keyStep(key: string): number {
    if (key === 'ArrowLeft') return -KEY_STEP_PX;
    if (key === 'ArrowRight') return KEY_STEP_PX;
    return 0;
  }

  function onKeydown(event: KeyboardEvent): void {
    const step = keyStep(event.key);
    if (step === 0) return;
    event.preventDefault();
    onresize(step);
  }

  function onMove(event: PointerEvent): void {
    onresize(event.clientX - lastX);
    lastX = event.clientX;
  }

  function stop(): void {
    dragging = false;
    window.removeEventListener('pointermove', onMove);
    window.removeEventListener('pointerup', stop);
  }

  function start(event: PointerEvent): void {
    dragging = true;
    lastX = event.clientX;
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', stop);
  }
</script>

<button type="button" class="splitter" class:dragging aria-label={label} onpointerdown={start} onkeydown={onKeydown}
></button>

<style>
  .splitter {
    width: 6px;
    padding: 0;
    border: 0;
    border-radius: 0;
    cursor: col-resize;
    background: transparent;
    position: relative;
  }
  .splitter::after {
    content: '';
    position: absolute;
    top: 0;
    bottom: 0;
    left: 2px;
    width: 2px;
    background: transparent;
  }
  .splitter:hover::after,
  .splitter.dragging::after {
    background: var(--brand);
  }
  .splitter:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
