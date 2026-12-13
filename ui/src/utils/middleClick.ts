const MIDDLE_BUTTON = 1;

export function middleClick(action: () => void) {
  return {
    onmousedown: (event: MouseEvent) => event.button === MIDDLE_BUTTON && event.preventDefault(),
    onauxclick: (event: MouseEvent) => event.button === MIDDLE_BUTTON && action(),
  };
}
