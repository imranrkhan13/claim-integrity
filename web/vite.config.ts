import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// GitHub Pages serves a project site from /<repo>/, so assets need that base.
// `npm run build -- --base=/` still works for a root deploy.
export default defineConfig({
  plugins: [react()],
  base: process.env.VITE_BASE ?? '/claim-integrity/',
})
