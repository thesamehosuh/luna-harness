import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'
import { readFileSync } from 'node:fs'

// Luna launcher — shared dashboard styling inside a Tauri window.
//
// Port 5175 keeps us out of the way of `web` (vite default 5173).
//
// `clearScreen: false` is the Tauri convention — they spawn vite as a child
// process and want our errors to stay visible.

const host = process.env.TAURI_DEV_HOST
const webPublicDir = path.resolve(import.meta.dirname, '../../web/public')
const bundledFonts = [
  'fonts-luna/Manrope-Variable.ttf',
  'fonts-luna/DMSerifDisplay-Regular.ttf',
  'fonts-terminal/JetBrainsMono-Regular.woff2',
  'fonts-terminal/JetBrainsMono-Bold.woff2',
  'fonts-terminal/JetBrainsMono-Italic.woff2',
]
const bundledFontLicenses = [
  'fonts-luna/Manrope-OFL.txt',
  'fonts-luna/DMSerifDisplay-OFL.txt',
  'fonts-terminal/JetBrainsMono-OFL.txt',
]

export default defineConfig({
  plugins: [react(), tailwindcss(), {
    name: 'luna-fonts-and-notices',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const rel = req.url?.replace(/^\/+/, '').split('?')[0] ?? ''
        if (bundledFonts.includes(rel)) {
          res.setHeader('Content-Type', rel.endsWith('.woff2') ? 'font/woff2' : 'font/ttf')
          res.end(readFileSync(path.resolve(webPublicDir, rel)))
          return
        }
        next()
      })
    },
    generateBundle() {
      for (const file of bundledFonts) {
        this.emitFile({ type: 'asset', fileName: file, source: readFileSync(path.resolve(webPublicDir, file)) })
      }
      for (const file of bundledFontLicenses) {
        this.emitFile({ type: 'asset', fileName: `licenses/${path.basename(file)}`, source: readFileSync(path.resolve(webPublicDir, file)) })
      }
    }
  }],
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, '../../web/src')
    }
  },
  clearScreen: false,
  publicDir: false, // The thin Luna screen uses its own inline vector mark.
  server: {
    port: 5175,
    strictPort: true,
    host: host || '127.0.0.1',
    hmr: host
      ? {
          protocol: 'ws',
          host,
          port: 5176
        }
      : undefined,
    watch: {
      // Don't watch the Rust side — tauri-cli handles it.
      ignored: ['**/src-tauri/**']
    }
  },
  build: {
    target: 'esnext',
    outDir: 'dist',
    emptyOutDir: true
  }
})
