import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
  plugins: [react()],
  server: { port: 5300, strictPort: true, proxy: {
      '/api': {
        target: 'http://localhost:8766',
        changeOrigin: true,
        configure: (proxy) => {
          proxy.on('proxyRes', (proxyRes) => {
            proxyRes.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            proxyRes.headers['Pragma'] = 'no-cache'
            proxyRes.headers['Expires'] = '0'
          })
        }
      }
    } }
})
