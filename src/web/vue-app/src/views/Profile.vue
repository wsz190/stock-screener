<template>
  <div class="profile-container">
    <!-- 头部 -->
    <div class="profile-header">
      <div class="avatar-large">👤</div>
      <div class="user-detail">
        <h2>{{ userInfo.username }}</h2>
        <p v-if="userInfo.email">{{ userInfo.email }}</p>
        <p v-else class="no-email">未绑定邮箱</p>
      </div>
      <button class="btn-close" @click="$emit('close')">✕</button>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-cards">
      <div class="stat-card">
        <div class="stat-icon">📈</div>
        <div class="stat-num">{{ userInfo.scan_count || 0 }}</div>
        <div class="stat-label">筛选次数</div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">⭐</div>
        <div class="stat-num">{{ userInfo.watchlist_count || 0 }}</div>
        <div class="stat-label">自选股</div>
      </div>
      <div class="stat-card">
        <div class="stat-icon">🔢</div>
        <div class="stat-num">{{ userInfo.login_count || 0 }}</div>
        <div class="stat-label">登录次数</div>
      </div>
    </div>

    <!-- 账户信息 -->
    <div class="section">
      <h3 class="section-title">📋 账户信息</h3>
      <div class="info-list">
        <div class="info-item">
          <span class="info-label">用户名</span>
          <span class="info-value">{{ userInfo.username }}</span>
        </div>
        <div class="info-item">
          <span class="info-label">注册时间</span>
          <span class="info-value">{{ formatDate(userInfo.created_at) }}</span>
        </div>
        <div class="info-item">
          <span class="info-label">最后登录</span>
          <span class="info-value">{{ formatDate(userInfo.last_login) }}</span>
        </div>
      </div>
    </div>

    <!-- 修改资料 -->
    <div class="section">
      <h3 class="section-title">✏️ 修改资料</h3>
      <div class="form">
        <div class="form-row">
          <label>邮箱地址</label>
          <input type="email" v-model="editForm.email" placeholder="用于找回密码和接收通知">
        </div>
        <div v-if="editError" class="alert alert-error">{{ editError }}</div>
        <div v-if="editSuccess" class="alert alert-success">{{ editSuccess }}</div>
        <button class="btn btn-primary" @click="updateProfile" :disabled="editLoading">
          {{ editLoading ? '保存中...' : '保存修改' }}
        </button>
      </div>
    </div>

    <!-- 修改密码 -->
    <div class="section">
      <h3 class="section-title">🔐 修改密码</h3>
      <div class="form">
        <div class="form-row">
          <label>当前密码</label>
          <input type="password" v-model="passwordForm.oldPassword" placeholder="输入当前密码">
        </div>
        <div class="form-row">
          <label>新密码</label>
          <input type="password" v-model="passwordForm.newPassword" placeholder="至少6个字符">
        </div>
        <div class="form-row">
          <label>确认新密码</label>
          <input type="password" v-model="passwordForm.confirmPassword" placeholder="再次输入新密码">
        </div>
        <div v-if="pwdError" class="alert alert-error">{{ pwdError }}</div>
        <div v-if="pwdSuccess" class="alert alert-success">{{ pwdSuccess }}</div>
        <button class="btn btn-primary" @click="changePassword" :disabled="pwdLoading">
          {{ pwdLoading ? '修改中...' : '修改密码' }}
        </button>
      </div>
    </div>

    <!-- 登录历史 -->
    <div class="section">
      <h3 class="section-title">📜 登录历史</h3>
      <div v-if="loginHistory.length" class="history-list">
        <div v-for="(item, index) in loginHistory" :key="index" class="history-item">
          <div class="history-icon">{{ item.success ? '✅' : '❌' }}</div>
          <div class="history-info">
            <div class="history-time">{{ formatDate(item.login_time) }}</div>
            <div class="history-device">{{ item.user_agent || '未知设备' }}</div>
          </div>
        </div>
      </div>
      <div v-else class="empty-history">
        <p>暂无登录记录</p>
      </div>
    </div>

    <!-- 危险区域 -->
    <div class="section danger-zone">
      <h3 class="section-title">⚠️ 危险操作</h3>
      <div class="danger-content">
        <div class="danger-info">
          <p>删除账户后，所有数据将无法恢复</p>
        </div>
        <button class="btn btn-danger" @click="showDeleteModal = true">
          删除账户
        </button>
      </div>
    </div>

    <!-- 退出登录 -->
    <div class="section">
      <button class="btn btn-secondary btn-full" @click="handleLogout">
        退出登录
      </button>
    </div>

    <!-- 删除确认弹窗 -->
    <div v-if="showDeleteModal" class="confirm-modal">
      <div class="confirm-content">
        <h4>确认删除账户</h4>
        <p>确定要删除账户 <strong>{{ userInfo.username }}</strong> 吗？</p>
        <p class="warning">此操作不可恢复！</p>
        <div class="form-row">
          <label>输入 DELETE 确认</label>
          <input type="text" v-model="deleteConfirmText" placeholder="DELETE">
        </div>
        <div class="confirm-actions">
          <button class="btn btn-secondary" @click="showDeleteModal = false">取消</button>
          <button class="btn btn-danger" @click="confirmDelete" :disabled="deleteConfirmText !== 'DELETE'">
            确认删除
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { api } from '../api'

const emit = defineEmits(['close', 'logout'])

const userInfo = ref({
  username: '',
  email: '',
  created_at: '',
  last_login: '',
  login_count: 0,
  watchlist_count: 0,
  scan_count: 0
})

const loginHistory = ref([])

const editForm = reactive({ email: '' })
const passwordForm = reactive({ oldPassword: '', newPassword: '', confirmPassword: '' })

const editLoading = ref(false)
const pwdLoading = ref(false)
const deleteLoading = ref(false)
const showDeleteModal = ref(false)
const deleteConfirmText = ref('')

const editError = ref('')
const editSuccess = ref('')
const pwdError = ref('')
const pwdSuccess = ref('')

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const loadUserInfo = async () => {
  try {
    const info = await api.getMe()
    userInfo.value = info
    editForm.email = info.email || ''
  } catch (e) {
    console.error('获取用户信息失败:', e)
  }
}

const loadLoginHistory = async () => {
  try {
    const history = await api.getLoginHistory()
    loginHistory.value = history || []
  } catch (e) {
    console.error('获取登录历史失败:', e)
  }
}

const updateProfile = async () => {
  editError.value = ''
  editSuccess.value = ''
  
  editLoading.value = true
  try {
    await api.updateMe({ email: editForm.email })
    editSuccess.value = '资料已更新'
    await loadUserInfo()
  } catch (e) {
    editError.value = e.response?.data?.detail || '更新失败'
  } finally {
    editLoading.value = false
  }
}

const changePassword = async () => {
  pwdError.value = ''
  pwdSuccess.value = ''
  
  if (!passwordForm.oldPassword) {
    pwdError.value = '请输入当前密码'
    return
  }
  if (!passwordForm.newPassword) {
    pwdError.value = '请输入新密码'
    return
  }
  if (passwordForm.newPassword.length < 6) {
    pwdError.value = '新密码至少6个字符'
    return
  }
  if (passwordForm.newPassword !== passwordForm.confirmPassword) {
    pwdError.value = '两次密码不一致'
    return
  }

  pwdLoading.value = true
  try {
    await api.updateMe({
      old_password: passwordForm.oldPassword,
      new_password: passwordForm.newPassword
    })
    pwdSuccess.value = '密码已修改'
    passwordForm.oldPassword = ''
    passwordForm.newPassword = ''
    passwordForm.confirmPassword = ''
  } catch (e) {
    pwdError.value = e.response?.data?.detail || '修改失败'
  } finally {
    pwdLoading.value = false
  }
}

const confirmDelete = async () => {
  if (deleteConfirmText.value !== 'DELETE') return
  
  deleteLoading.value = true
  try {
    await api.deleteAccount()
    emit('logout')
  } catch (e) {
    console.error('删除失败:', e)
  } finally {
    deleteLoading.value = false
  }
}

const handleLogout = async () => {
  await api.logout()
  emit('logout')
}

onMounted(() => {
  loadUserInfo()
  loadLoginHistory()
})
</script>

<style scoped>
.profile-container {
  padding: 0;
}

/* 头部 */
.profile-header {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 25px;
  background: linear-gradient(135deg, rgba(0,212,255,0.1) 0%, rgba(0,0,0,0) 100%);
  border-bottom: 1px solid var(--border);
  position: relative;
}

.avatar-large {
  width: 70px;
  height: 70px;
  background: rgba(0,212,255,0.2);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 2.5em;
}

.user-detail {
  flex: 1;
}

.user-detail h2 {
  margin: 0 0 5px;
  font-size: 1.4em;
}

.user-detail p {
  margin: 0;
  color: var(--text2);
  font-size: 0.9em;
}

.no-email {
  color: var(--text2);
  font-style: italic;
}

.btn-close {
  position: absolute;
  top: 15px;
  right: 15px;
  width: 32px;
  height: 32px;
  background: rgba(255,255,255,0.1);
  border: none;
  border-radius: 50%;
  color: var(--text2);
  cursor: pointer;
  font-size: 1em;
  transition: all 0.2s;
}

.btn-close:hover {
  background: rgba(255,255,255,0.2);
  color: var(--text);
}

/* 统计卡片 */
.stats-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  padding: 20px 25px;
  border-bottom: 1px solid var(--border);
}

.stat-card {
  text-align: center;
  padding: 15px 10px;
  background: rgba(0,0,0,0.2);
  border-radius: 12px;
}

.stat-icon {
  font-size: 1.5em;
  margin-bottom: 5px;
}

.stat-num {
  font-size: 1.5em;
  font-weight: bold;
  color: var(--accent);
}

.stat-label {
  font-size: 0.75em;
  color: var(--text2);
  margin-top: 3px;
}

/* 区块 */
.section {
  padding: 20px 25px;
  border-bottom: 1px solid var(--border);
}

.section:last-child {
  border-bottom: none;
}

.section-title {
  margin: 0 0 15px;
  font-size: 1em;
  color: var(--text2);
}

/* 信息列表 */
.info-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.info-item {
  display: flex;
  justify-content: space-between;
  padding: 10px 15px;
  background: rgba(0,0,0,0.2);
  border-radius: 8px;
}

.info-label {
  color: var(--text2);
  font-size: 0.9em;
}

.info-value {
  font-weight: 500;
}

/* 表单 */
.form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.form-row {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-row label {
  font-size: 0.85em;
  color: var(--text2);
}

.form-row input {
  padding: 10px 14px;
  background: rgba(0,0,0,0.3);
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text);
  font-size: 0.95em;
}

.form-row input:focus {
  outline: none;
  border-color: var(--accent);
}

/* 提示框 */
.alert {
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 0.85em;
}

.alert-error {
  background: rgba(248,113,113,0.1);
  color: #f87171;
  border: 1px solid rgba(248,113,113,0.3);
}

.alert-success {
  background: rgba(74,222,128,0.1);
  color: #4ade80;
  border: 1px solid rgba(74,222,128,0.3);
}

/* 历史记录 */
.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
}

.history-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: rgba(0,0,0,0.2);
  border-radius: 8px;
}

.history-icon {
  font-size: 1.2em;
}

.history-info {
  flex: 1;
}

.history-time {
  font-size: 0.85em;
  font-weight: 500;
}

.history-device {
  font-size: 0.75em;
  color: var(--text2);
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.empty-history {
  text-align: center;
  padding: 30px;
  color: var(--text2);
}

/* 危险区域 */
.danger-zone {
  background: rgba(248,113,113,0.05);
}

.danger-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
}

.danger-info p {
  margin: 0;
  font-size: 0.85em;
  color: var(--text2);
}

.warning {
  color: var(--red) !important;
  font-weight: bold;
  margin-top: 5px !important;
}

/* 按钮 */
.btn-full {
  width: 100%;
  padding: 12px;
}

.btn-danger {
  background: rgba(248,113,113,0.2);
  color: var(--red);
  border: 1px solid var(--red);
  padding: 10px 20px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.9em;
}

.btn-danger:hover {
  background: rgba(248,113,113,0.3);
}

/* 确认弹窗 */
.confirm-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0,0,0,0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1001;
}

.confirm-content {
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 25px;
  width: 90%;
  max-width: 400px;
}

.confirm-content h4 {
  margin: 0 0 15px;
  font-size: 1.2em;
}

.confirm-content p {
  margin: 0 0 10px;
  color: var(--text2);
}

.confirm-actions {
  display: flex;
  gap: 10px;
  margin-top: 20px;
}

.confirm-actions .btn {
  flex: 1;
  padding: 10px;
}
</style>
