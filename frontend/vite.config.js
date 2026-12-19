import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const backendTarget = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/products': backendTarget,
      '/customers': backendTarget,
      '/transactions': backendTarget,
      '/sales': backendTarget,
      '/payments': backendTarget,
      '/restocks': backendTarget,
      '/copilot': backendTarget,
      '/receipts': backendTarget,
    },
  },
})
