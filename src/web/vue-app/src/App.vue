<template>
  <!-- 登录页面 -->
  <Login v-if="!isLoggedIn" @login="handleLogin" />
  
  <!-- 主应用 -->
  <div v-else class="app-container">
    <!-- 侧边栏 -->
    <aside class="sidebar">
      <div class="logo">
        <h1>📈 王炸智能选股</h1>
        <div class="subtitle">技术分析系统</div>
      </div>
      
      <nav class="menu">
        <div 
          v-for="item in menuItems" 
          :key="item.id"
          class="menu-item"
          :class="{ active: currentPage === item.id }"
          @click="currentPage = item.id"
        >
          <span class="icon">{{ item.icon }}</span>
          <span class="text">{{ item.name }}</span>
          <span v-if="item.badge" class="badge">{{ item.badge }}</span>
        </div>
      </nav>
      
      <!-- 用户信息 - 可点击打开个人中心 -->
      <div class="user-section" @click="showProfile = true">
        <div class="user-avatar">👤</div>
        <div class="user-info">
          <div class="user-name">{{ currentUser?.username || '用户' }}</div>
          <div class="user-hint">点击管理账户</div>
        </div>
      </div>
    </aside>

    <!-- 主内容 -->
    <main class="main-content">
      <Dashboard v-if="currentPage === 'dashboard'" @navigate="currentPage = $event" @analyze="goToAnalysis" />
      <Screener v-else-if="currentPage === 'screener'" @analyze="goToAnalysis" />
      <Alerts v-else-if="currentPage === 'alerts'" @analyze="goToAnalysis" />
      <Watchlist v-else-if="currentPage === 'watchlist'" @analyze="goToAnalysis" />
      <Strategies v-else-if="currentPage === 'strategies'" @analyze="goToAnalysis" />
      <Analysis v-else-if="currentPage === 'analysis'" :initial-code="analyzeCode" />
      <Config v-else-if="currentPage === 'config'" />
      <Settings v-else-if="currentPage === 'settings'" />
      <About v-else-if="currentPage === 'about'" />
    </main>

    <!-- 个人中心弹窗（放在app-container内） -->
    <Transition name="fade">
      <div v-if="showProfile" class="modal-overlay" @click.self="showProfile = false">
        <div class="profile-modal">
          <Profile 
            @close="showProfile = false" 
            @logout="handleLogout" 
          />
        </div>
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useAppStore } from './stores/app'
import Login from './views/Login.vue'
import Profile from './views/Profile.vue'
import Dashboard from './views/Dashboard.vue'
import Screener from './views/Screener.vue'
import Alerts from './views/Alerts.vue'
import Watchlist from './views/Watchlist.vue'
import Strategies from './views/Strategies.vue'
import Analysis from './views/Analysis.vue'
import Config from './views/Config.vue'
import Settings from './views/Settings.vue'
import About from './views/About.vue'

const store = useAppStore()
const currentPage = ref('dashboard')
const isLoggedIn = ref(false)
const showProfile = ref(false)
const currentUser = ref(null)

// 检查登录状态
onMounted(() => {
  const user = localStorage.getItem('stock_user')
  if (user) {
    currentUser.value = JSON.parse(user)
    isLoggedIn.value = true
  }
})

const handleLogin = (user) => {
  currentUser.value = user
  isLoggedIn.value = true
}

const handleLogout = () => {
  localStorage.removeItem('auth_token')
  localStorage.removeItem('stock_user')
  isLoggedIn.value = false
  currentUser.value = null
  showProfile.value = false
}
const analyzeCode = ref('')

const menuItems = [
  { id: 'dashboard', icon: '🏠', name: '主页概览' },
  { id: 'screener', icon: '🎯', name: '全A股筛选' },
  { id: 'alerts', icon: '🔴', name: '异动监控' },
  { id: 'watchlist', icon: '⭐', name: '自选股' },
  { id: 'strategies', icon: '📋', name: '策略选股' },
  { id: 'analysis', icon: '📈', name: '个股分析' },
  { id: 'config', icon: '📊', name: '指标配置' },
  { id: 'settings', icon: '⚙️', name: '系统设置' },
  { id: 'about', icon: 'ℹ️', name: '关于系统' }
]

const goToAnalysis = (code) => {
  analyzeCode.value = code
  currentPage.value = 'analysis'
}

// 时间更新
let timer
onMounted(() => {
  timer = setInterval(() => store.updateTime(), 1000)
})

onUnmounted(() => {
  clearInterval(timer)
})
</script>

<style scoped>
.app-container {
  display: flex;
  height: 100vh;
  background: var(--bg);
}

.sidebar {
  width: 220px;
  background: var(--bg2);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  padding: 20px 0;
}

.logo {
  padding: 0 20px 20px;
  border-bottom: 1px solid var(--border);
}

.logo h1 {
  margin: 0;
  font-size: 1.1em;
  color: var(--text);
}

.subtitle {
  font-size: 0.75em;
  color: var(--text2);
  margin-top: 5px;
}

.menu {
  flex: 1;
  padding: 15px 10px;
  overflow-y: auto;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 15px;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  color: var(--text2);
  margin-bottom: 5px;
}

.menu-item:hover {
  background: rgba(255,255,255,0.05);
  color: var(--text);
}

.menu-item.active {
  background: rgba(0,212,255,0.15);
  color: var(--accent);
}

.menu-item .icon {
  font-size: 1.2em;
}

.menu-item .text {
  flex: 1;
  font-size: 0.9em;
}

.badge {
  background: var(--accent);
  color: #fff;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 0.75em;
}

.main-content {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
}

/* 用户区域 */
.user-section {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 15px;
  margin: 15px;
  background: rgba(0,0,0,0.2);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.user-section:hover {
  background: rgba(0,212,255,0.1);
}

.user-avatar {
  width: 40px;
  height: 40px;
  background: rgba(0,212,255,0.2);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.2em;
  flex-shrink: 0;
}

.user-info {
  flex: 1;
  min-width: 0;
}

.user-name {
  font-weight: 600;
  font-size: 0.9em;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-hint {
  font-size: 0.7em;
  color: var(--text2);
  margin-top: 2px;
}

/* 个人中心弹窗 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0,0,0,0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 20px;
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.profile-modal {
  width: 100%;
  max-width: 550px;
  max-height: 90vh;
  overflow-y: auto;
  background: var(--bg2);
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.5);
}
</style>
