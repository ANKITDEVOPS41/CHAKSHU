import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const server = {
  host: '127.0.0.1',
  port: 5173,
  strictPort: true,
  proxy: { '/api': 'http://127.0.0.1:8000' },
}
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server,
  preview: server,
  build: {
    rollupOptions: {
      output: { manualChunks: { react: ['react', 'react-dom/client'], charts: ['recharts'] } },
    },
  },
})
