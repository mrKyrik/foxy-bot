import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    allowedHosts: true
  },
  build: {
    rollupOptions: {
      output: {
        // Vendor split for cache stability: deps change far less often
        // than app code, so returning visitors keep these chunks cached
        // when the app chunk rotates. Bytes are unchanged — the win is
        // cache lifetime, not size. Only deps used by the shell belong
        // here: clsx/tailwind-merge (the `cn` util used by the one
        // surviving charts file, tooltip/tooltip-content) stays out
        // so it is not preloaded with the initial chunk. The rest of
        // the vendored charts tree (incl. all d3-scale/d3-shape and
        // motion chart components) was unreachable from any page —
        // only charts/tooltip/tooltip-content is imported, via
        // LogGanttChart and the log pages — and has been removed.
        manualChunks(id) {
          if (!id.includes('node_modules')) return undefined
          if (/[\\/]node_modules[\\/](react|react-dom|scheduler|react-router|react-router-dom)[\\/]/.test(id)) {
            return 'vendor-react'
          }
          if (/[\\/]node_modules[\\/](framer-motion|motion|motion-dom|motion-utils)[\\/]/.test(id)) {
            return 'vendor-motion'
          }
          if (/[\\/]node_modules[\\/](lucide-react|axios)[\\/]/.test(id)) {
            return 'vendor-libs'
          }
          return undefined
        },
      },
    },
  }
})
