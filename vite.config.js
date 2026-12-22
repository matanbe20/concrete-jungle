import { defineConfig } from 'vite';
export default defineConfig(({ command, isPreview }) => ({ base: command === 'build' || isPreview ? '/concrete-jungle/' : '/', server: { port: 5178, strictPort: true }, build: { target: 'esnext', chunkSizeWarningLimit: 4000 }, worker: { format: 'es' }, optimizeDeps: { esbuildOptions: { target: 'esnext' } } }));
