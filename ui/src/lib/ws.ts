export interface WsHandlers {
  onOpen?: () => void;
  onMessage?: (data: unknown) => void;
  onBinary?: (data: ArrayBuffer) => void;
  onClose?: (event: CloseEvent) => void;
  reconnect?: boolean;
}

export interface WsHandle {
  send: (data: unknown) => void;
  close: () => void;
}

export const RECONNECT_DELAYS_MS = [1000, 2000, 5000];

export function wsUrl(path: string, loc: Location = window.location): string {
  const scheme = loc.protocol === 'https:' ? 'wss' : 'ws';
  return `${scheme}://${loc.host}${path}`;
}

export type WsPath = string | (() => string);

export function openWs(path: WsPath, handlers: WsHandlers): WsHandle {
  let socket: WebSocket | null = null;
  let closed = false;
  let attempt = 0;

  const connect = (): void => {
    socket = new WebSocket(wsUrl(typeof path === 'string' ? path : path()));
    socket.binaryType = 'arraybuffer';
    socket.onopen = () => {
      attempt = 0;
      handlers.onOpen?.();
    };
    socket.onmessage = (event: MessageEvent) => {
      if (event.data instanceof ArrayBuffer) handlers.onBinary?.(event.data);
      else handlers.onMessage?.(JSON.parse(event.data as string));
    };
    socket.onclose = (event: CloseEvent) => {
      if (closed || !handlers.reconnect) return handlers.onClose?.(event);
      const delay = RECONNECT_DELAYS_MS[Math.min(attempt, RECONNECT_DELAYS_MS.length - 1)];
      attempt += 1;
      setTimeout(connect, delay);
    };
  };

  connect();

  return {
    send: (data) => socket?.send(JSON.stringify(data)),
    close: () => {
      closed = true;
      socket?.close();
    },
  };
}
