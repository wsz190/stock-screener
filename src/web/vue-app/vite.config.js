import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import fs from 'fs'

function syncToWebRoot() {
  return {
    name: 'sync-to-web-root',
    closeBundle() {
      const distDir = resolve(__dirname, '../dist')
      const webDir = resolve(__dirname, '..')
      fs.copyFileSync(resolve(distDir, 'index.html'), resolve(webDir, 'index.html'))
      const assetsDir = resolve(distDir, 'assets')
      const targetDir = resolve(webDir, 'assets')
      if (!fs.existsSync(targetDir)) fs.mkdirSync(targetDir)
      fs.readdirSync(assetsDir).forEach(file => {
        fs.copyFileSync(resolve(assetsDir, file), resolve(targetDir, file))
      })
      console.log('✅ 已自动同步到web目录')
    }
  }
}

export default defineConfig({
  plugins: [vue(), syncToWebRoot()],
  server: {
    port: 3000,
    proxy: {
      // 所有请求都代理到后端
      '/': {
        target: 'http://localhost:8765',
        changeOrigin: true
      }
    }
  },
  build: {
    outDir: '../dist',
    emptyOutDir: true
  }
})
