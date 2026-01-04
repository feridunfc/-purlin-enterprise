import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // Network üzerinden erişime izin ver
    port: 5173, // Portu sabitle
    watch: {
      usePolling: true // Dosya değişikliklerini daha iyi yakala
    }
  },
  resolve: {
    dedupe: ['react', 'react-dom'] // React sürüm çakışmalarını önle
  }
})