import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Requests to /api go to the Python backend (app/server.py).
  server: { proxy: { '/api': 'http://127.0.0.1:5000' } },
})
