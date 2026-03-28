import axios from 'axios'

// 直接调用后端，不走/api前缀
const request = axios.create({
  baseURL: 'http://localhost:8765',
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' }
})

// 请求拦截器：添加token
request.interceptors.request.use(config => {
  const token = localStorage.getItem('auth_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器
request.interceptors.response.use(
  response => response,
  error => {
    if (error.response?.status === 401) {
      localStorage.removeItem('auth_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('stock_user')
    }
    return Promise.reject(error)
  }
)

export const api = {
  // 认证
  async register(username, password, email = '') {
    const res = await request.post('/api/auth/register', { username, password, email })
    if (res.data.success) {
      localStorage.setItem('auth_token', res.data.access_token)
      if (res.data.refresh_token) localStorage.setItem('refresh_token', res.data.refresh_token)
      localStorage.setItem('stock_user', JSON.stringify(res.data.user))
    }
    return res.data
  },

  async login(username, password, remember = false) {
    const res = await request.post('/api/auth/login', { username, password, remember })
    if (res.data.success) {
      localStorage.setItem('auth_token', res.data.access_token)
      if (res.data.refresh_token) localStorage.setItem('refresh_token', res.data.refresh_token)
      localStorage.setItem('stock_user', JSON.stringify(res.data.user))
    }
    return res.data
  },

  async logout() {
    try { await request.post('/api/auth/logout') } 
    finally {
      localStorage.removeItem('auth_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('stock_user')
    }
  },

  async getMe() { return (await request.get('/api/auth/me')).data },
  async updateMe(data) { return (await request.put('/api/auth/me', data)).data },
  async deleteAccount() {
    await request.delete('/api/auth/me')
    localStorage.removeItem('auth_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('stock_user')
  },
  async getLoginHistory() { return (await request.get('/api/auth/history')).data },
  isLoggedIn() { return !!localStorage.getItem('auth_token') },
  getLocalUser() {
    const user = localStorage.getItem('stock_user')
    return user ? JSON.parse(user) : null
  },

  // 股票
  async health() { return (await request.get('/health')).data },
  async getQuote(code) { return (await request.get(`/quote/${code}`)).data },
  async analyze(code) { return (await request.get(`/analyze/${code}`)).data },
  async scan(filters = {}, limit = 50) {
    return (await request.post('/scan', { filters, limit })).data
  },
  async realtimeScan(filters = {}, limit = 50) {
    return (await request.post('/scan/realtime', { filters, limit })).data
  },
  async scanDoubleGold(limit = 50) { return (await request.post('/scan/double-gold', { limit })).data },
  async scanBullArrangement(limit = 50) { return (await request.post('/scan/bull-arrangement', { limit })).data },
  async scanLimitUp(limit = 50) { return (await request.post('/scan/limit-up', { limit })).data },
  async getDataSourceStatus() { return (await request.get('/datasource/status')).data }
}
