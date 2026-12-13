import { fileURLToPath, URL } from 'node:url';
import type { ProxyOptions } from 'vite';
import { loadEnv } from 'vite';
import { defineConfig } from 'vitest/config';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import Icons from 'unplugin-icons/vite';

// ============================
// Config
// ============================

const DEFAULT_BACKEND = 'https://127.0.0.1:8443';
const BACKEND_ENV = 'SAIG_API_URL';
const INSECURE_ENV = 'SAIG_API_INSECURE';

// ============================
// Helpers
// ============================

// The server checks that the WebSocket origin matches its own host, so present the backend's origin.
function backendProxy(target: string, verifyTls: boolean, ws: boolean): ProxyOptions {
  const origin = new URL(target).origin;
  return {
    target,
    ws,
    changeOrigin: true,
    secure: verifyTls,
    configure: (proxy) => {
      proxy.on('proxyReq', (req) => req.setHeader('origin', origin));
      proxy.on('proxyReqWs', (req) => req.setHeader('origin', origin));
    },
  };
}

// ============================
// Entry point
// ============================

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'SAIG_');
  const backend = env[BACKEND_ENV] || DEFAULT_BACKEND;
  const verifyTls = env[INSECURE_ENV] !== '1' && !backend.startsWith(DEFAULT_BACKEND);

  return {
    plugins: [svelte(), Icons({ compiler: 'svelte', scale: 1 })],
    resolve: {
      alias: { $lib: fileURLToPath(new URL('./src/lib', import.meta.url)) },
    },
    server: {
      proxy: {
        '/api': backendProxy(backend, verifyTls, false),
        '/ws': backendProxy(backend, verifyTls, true),
      },
    },
    build: {
      outDir: '../saig_job/web/static',
      emptyOutDir: true,
    },
    test: {
      environment: 'jsdom',
      include: ['tests/**/*.test.ts'],
    },
  };
});
