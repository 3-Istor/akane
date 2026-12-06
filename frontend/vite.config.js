import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import kanjiCanvasNotice from './vite.notices.js'
import sizeBudget from './vite.budget.js'
import serviceWorker from './vite.sw.js'

const backendHost = process.env.BACKEND_HOST || 'http://localhost:8000';

export default defineConfig({
  plugins: [react(), kanjiCanvasNotice(), sizeBudget(), serviceWorker()],
  // Tests run in French unless they pick a language (src/test-setup.js).
  test: {
    setupFiles: ['./src/test-setup.js'],
  },
  server: {
    port: 3001,
    host: true, 
    allowedHosts: true,
    watch: {
      usePolling: true,
    },
    proxy: {
      '/api': {
        target: backendHost,
        changeOrigin: true,
        rewrite: (path) => path
      }
    }
  }
})
