import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  server: {
    historyApiFallback: true,
  },
  plugins: [react()],
  base: '/',
})