import { defineStore } from 'pinia'
import { api } from '../api'

export const useAppStore = defineStore('app', {
  state: () => ({
    // 当前页面
    currentPage: 'dashboard',
    
    // 扫描结果
    scanResults: [],
    scanLoading: false,
    
    // 自选股
    watchlist: JSON.parse(localStorage.getItem('watchlist') || '[]'),
    
    // 当前股票详情
    currentStock: null,
    
    // 数据源状态
    dataSourceStatus: null,
    
    // 系统时间
    currentTime: ''
  }),

  getters: {
    watchlistCount: (state) => state.watchlist.length
  },

  actions: {
    // 切换页面
    setPage(page) {
      this.currentPage = page
    },

    // 扫描
    async scan(filters = {}, limit = 50) {
      this.scanLoading = true
      try {
        const result = await api.scan(filters, limit)
        this.scanResults = result.results
        return result
      } finally {
        this.scanLoading = false
      }
    },

    // 获取股票详情
    async getStockDetail(code) {
      const data = await api.analyze(code)
      this.currentStock = data
      return data
    },

    // 添加自选股
    addWatchlist(code) {
      if (!this.watchlist.includes(code)) {
        this.watchlist.push(code)
        localStorage.setItem('watchlist', JSON.stringify(this.watchlist))
      }
    },

    // 移除自选股
    removeWatchlist(code) {
      this.watchlist = this.watchlist.filter(c => c !== code)
      localStorage.setItem('watchlist', JSON.stringify(this.watchlist))
    },

    // 更新时间
    updateTime() {
      this.currentTime = new Date().toLocaleTimeString('zh-CN', { hour12: false })
    },

    // 获取数据源状态
    async fetchDataSourceStatus() {
      this.dataSourceStatus = await api.getDataSourceStatus()
    }
  }
})
