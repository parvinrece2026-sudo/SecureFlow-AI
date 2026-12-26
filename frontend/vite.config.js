import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import fs from 'node:fs'
import path from 'node:path'
import dotenv from 'dotenv'

const backendEnv = path.resolve(process.cwd(), '../backend/.env')

if (!fs.existsSync(backendEnv)) {
  throw new Error('Backend .env file not found.')
}

const env = dotenv.parse(fs.readFileSync(backendEnv))

if (!env.SECUREFLOW_API_KEY) {
  throw new Error('SECUREFLOW_API_KEY is missing from backend/.env.')
}

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api/gitlab': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        configure: (proxy) => {
          proxy.on('proxyReq', (proxyReq) => {
            proxyReq.setHeader('X-API-Key', env.SECUREFLOW_API_KEY)
          })
        },
      },
    },
  },
})
