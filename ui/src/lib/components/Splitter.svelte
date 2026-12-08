<script lang="ts">
  interface Props {
    label: string;
    onresize: (deltaPx: number) => void;
  }

  let { label, onresize }: Props = $props();
  let lastX = 0;
  let dragging = $state(false);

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

<div class="splitter" class:dragging role="separator" tabindex="0" aria-orientation="vertical" aria-label={label} onpointerdown={start}></div>

<style>
  .splitter { width: 6px; cursor: col-resize; background: transparent; position: relative; }
  .splitter::after { content: ''; position: absolute; top: 0; bottom: 0; left: 2px; width: 2px; background: transparent; }
  .splitter:hover::after, .splitter.dragging::after { background: var(--accent); }
  .splitter:focus-visible { box-shadow: var(--focus); }
</style>
