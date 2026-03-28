<template>
  <div class="login-container">
    <div class="login-card">
      <!-- Logo -->
      <div class="login-header">
        <div class="logo">📈</div>
        <h1>王炸智能选股</h1>
        <p class="subtitle">智能技术分析系统</p>
      </div>

      <!-- Tab切换 -->
      <div class="tab-switch">
        <button 
          class="tab-btn" 
          :class="{ active: mode === 'login' }"
          @click="mode = 'login'"
        >登录</button>
        <button 
          class="tab-btn" 
          :class="{ active: mode === 'register' }"
          @click="mode = 'register'"
        >注册</button>
      </div>

      <!-- 登录表单 -->
      <form v-if="mode === 'login'" @submit.prevent="handleLogin" class="login-form">
        <div class="form-group">
          <label>用户名</label>
          <input 
            type="text" 
            v-model="loginForm.username" 
            placeholder="请输入用户名"
            autocomplete="username"
            :disabled="loading"
          >
        </div>
        <div class="form-group">
          <label>
            密码
            <a href="#" class="forgot-link" @click.prevent="mode = 'forgot'">忘记密码?</a>
          </label>
          <div class="password-input">
            <input 
              :type="showPassword ? 'text' : 'password'" 
              v-model="loginForm.password" 
              placeholder="请输入密码"
              autocomplete="current-password"
              :disabled="loading"
            >
            <button type="button" class="toggle-password" @click="showPassword = !showPassword">
              {{ showPassword ? '👁️' : '👁️‍🗨️' }}
            </button>
          </div>
        </div>
        
        <div class="form-options">
          <label class="checkbox-label">
            <input type="checkbox" v-model="loginForm.remember">
            <span>记住我</span>
          </label>
        </div>

        <div v-if="errorMsg" class="alert alert-error">
          <span class="alert-icon">⚠️</span>
          {{ errorMsg }}
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading || !canLogin">
          <span v-if="loading" class="spinner"></span>
          <span v-else>{{ loading ? '登录中...' : '登录' }}</span>
        </button>
      </form>

      <!-- 注册表单 -->
      <form v-else-if="mode === 'register'" @submit.prevent="handleRegister" class="login-form">
        <div class="form-group">
          <label>用户名</label>
          <input 
            type="text" 
            v-model="registerForm.username" 
            placeholder="3-20个字符，可使用字母、数字和下划线"
            autocomplete="username"
            maxlength="20"
            :disabled="loading"
          >
          <span class="input-hint">支持字母、数字和下划线</span>
        </div>
        <div class="form-group">
          <label>邮箱（选填）</label>
          <input 
            type="email" 
            v-model="registerForm.email" 
            placeholder="用于找回密码"
            autocomplete="email"
            :disabled="loading"
          >
        </div>
        <div class="form-group">
          <label>密码</label>
          <div class="password-input">
            <input 
              :type="showPassword ? 'text' : 'password'" 
              v-model="registerForm.password" 
              placeholder="至少6个字符"
              autocomplete="new-password"
              :disabled="loading"
            >
            <button type="button" class="toggle-password" @click="showPassword = !showPassword">
              {{ showPassword ? '👁️' : '👁️‍🗨️' }}
            </button>
          </div>
          <!-- 密码强度 -->
          <div class="password-strength" v-if="registerForm.password">
            <div class="strength-bar">
              <div class="strength-fill" :class="passwordStrength.level" 
                   :style="{ width: passwordStrength.width }"></div>
            </div>
            <span class="strength-text" :class="passwordStrength.level">
              {{ passwordStrength.text }}
            </span>
          </div>
        </div>
        <div class="form-group">
          <label>确认密码</label>
          <input 
            type="password" 
            v-model="registerForm.confirmPassword" 
            placeholder="再次输入密码"
            autocomplete="new-password"
            :disabled="loading"
          >
        </div>

        <div v-if="errorMsg" class="alert alert-error">
          <span class="alert-icon">⚠️</span>
          {{ errorMsg }}
        </div>
        <div v-if="successMsg" class="alert alert-success">
          <span class="alert-icon">✅</span>
          {{ successMsg }}
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading || !canRegister">
          <span v-if="loading" class="spinner"></span>
          <span v-else>{{ loading ? '注册中...' : '创建账户' }}</span>
        </button>

        <p class="switch-mode">
          已有账户? <a href="#" @click.prevent="mode = 'login'">登录</a>
        </p>
      </form>

      <!-- 忘记密码 -->
      <div v-else-if="mode === 'forgot'" class="login-form">
        <div class="alert alert-info">
          <span class="alert-icon">💡</span>
          请联系管理员重置密码
        </div>
        <button class="btn btn-secondary btn-block" @click="mode = 'login'">
          返回登录
        </button>
      </div>

      <!-- 底部提示 -->
      <div class="login-footer">
        <p>登录即表示同意 <a href="#">服务条款</a> 和 <a href="#">隐私政策</a></p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { api } from '../api'

const emit = defineEmits(['login'])

const mode = ref('login')
const loading = ref(false)
const errorMsg = ref('')
const successMsg = ref('')
const showPassword = ref(false)

const loginForm = reactive({
  username: '',
  password: '',
  remember: false
})

const registerForm = reactive({
  username: '',
  email: '',
  password: '',
  confirmPassword: ''
})

// 清除消息
watch(mode, () => {
  errorMsg.value = ''
  successMsg.value = ''
  showPassword.value = false
})

// 密码强度计算
const passwordStrength = computed(() => {
  const pwd = registerForm.password
  if (!pwd) return { level: '', width: '0%', text: '' }
  
  let strength = 0
  if (pwd.length >= 6) strength++
  if (pwd.length >= 10) strength++
  if (/[A-Z]/.test(pwd)) strength++
  if (/[0-9]/.test(pwd)) strength++
  if (/[^A-Za-z0-9]/.test(pwd)) strength++
  
  if (strength <= 2) return { level: 'weak', width: '33%', text: '弱' }
  if (strength <= 3) return { level: 'medium', width: '66%', text: '中' }
  return { level: 'strong', width: '100%', text: '强' }
})

// 验证
const canLogin = computed(() => 
  loginForm.username.trim() && loginForm.password
)

const canRegister = computed(() => {
  const { username, password, confirmPassword } = registerForm
  return username.length >= 3 && password.length >= 6 && password === confirmPassword
})

// 登录
const handleLogin = async () => {
  errorMsg.value = ''
  
  if (!loginForm.username.trim()) {
    errorMsg.value = '请输入用户名'
    return
  }
  if (!loginForm.password) {
    errorMsg.value = '请输入密码'
    return
  }

  loading.value = true
  try {
    const result = await api.login(loginForm.username, loginForm.password, loginForm.remember)
    if (result.success) {
      emit('login', result.user)
    }
  } catch (e) {
    const detail = e.response?.data?.detail || '登录失败'
    if (detail.includes('锁定')) {
      errorMsg.value = '⚠️ ' + detail
    } else {
      errorMsg.value = '用户名或密码错误'
    }
  } finally {
    loading.value = false
  }
}

// 注册
const handleRegister = async () => {
  errorMsg.value = ''
  successMsg.value = ''
  
  const { username, password, confirmPassword, email } = registerForm
  
  if (username.length < 3 || username.length > 20) {
    errorMsg.value = '用户名必须为3-20个字符'
    return
  }
  if (!/^[a-zA-Z0-9_]+$/.test(username)) {
    errorMsg.value = '用户名只能包含字母、数字和下划线'
    return
  }
  if (password.length < 6) {
    errorMsg.value = '密码至少6个字符'
    return
  }
  if (password !== confirmPassword) {
    errorMsg.value = '两次密码不一致'
    return
  }

  loading.value = true
  try {
    const result = await api.register(username, password, email)
    if (result.success) {
      successMsg.value = '注册成功！正在跳转...'
      setTimeout(() => {
        emit('login', result.user)
      }, 1000)
    }
  } catch (e) {
    errorMsg.value = e.response?.data?.detail || '注册失败，请换个用户名试试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #0a0a1a 0%, #1a1a3a 100%);
  padding: 20px;
}

.login-card {
  width: 100%;
  max-width: 400px;
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 20px;
  padding: 40px;
  backdrop-filter: blur(10px);
}

.login-header {
  text-align: center;
  margin-bottom: 30px;
}

.logo {
  font-size: 3em;
  margin-bottom: 10px;
}

.login-header h1 {
  margin: 0;
  font-size: 1.5em;
  color: var(--text);
}

.subtitle {
  color: var(--text2);
  font-size: 0.9em;
  margin-top: 5px;
}

/* Tab切换 */
.tab-switch {
  display: flex;
  background: rgba(0,0,0,0.3);
  border-radius: 10px;
  padding: 4px;
  margin-bottom: 25px;
}

.tab-btn {
  flex: 1;
  padding: 10px;
  background: transparent;
  border: none;
  color: var(--text2);
  cursor: pointer;
  border-radius: 8px;
  font-size: 0.95em;
  transition: all 0.2s;
}

.tab-btn.active {
  background: var(--accent);
  color: #fff;
}

/* 表单 */
.login-form {
  margin-bottom: 20px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  color: var(--text2);
  font-size: 0.9em;
}

.form-group input {
  width: 100%;
  padding: 12px 16px;
  background: rgba(0,0,0,0.3);
  border: 1px solid var(--border);
  border-radius: 10px;
  color: var(--text);
  font-size: 1em;
  box-sizing: border-box;
  transition: border-color 0.2s;
}

.form-group input:focus {
  outline: none;
  border-color: var(--accent);
}

.form-group input:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.input-hint {
  display: block;
  margin-top: 5px;
  font-size: 0.8em;
  color: var(--text2);
}

/* 密码输入 */
.password-input {
  position: relative;
}

.password-input input {
  padding-right: 45px;
}

.toggle-password {
  position: absolute;
  right: 10px;
  top: 50%;
  transform: translateY(-50%);
  background: none;
  border: none;
  cursor: pointer;
  font-size: 1.2em;
  opacity: 0.6;
}

.toggle-password:hover {
  opacity: 1;
}

/* 密码强度 */
.password-strength {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 8px;
}

.strength-bar {
  flex: 1;
  height: 4px;
  background: rgba(255,255,255,0.1);
  border-radius: 2px;
  overflow: hidden;
}

.strength-fill {
  height: 100%;
  transition: width 0.3s, background-color 0.3s;
}

.strength-fill.weak { background: #f87171; }
.strength-fill.medium { background: #fbbf24; }
.strength-fill.strong { background: #4ade80; }

.strength-text {
  font-size: 0.8em;
  min-width: 30px;
}

.strength-text.weak { color: #f87171; }
.strength-text.medium { color: #fbbf24; }
.strength-text.strong { color: #4ade80; }

/* 选项 */
.form-options {
  margin-bottom: 20px;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: var(--text2);
  font-size: 0.9em;
}

.checkbox-label input {
  width: 18px;
  height: 18px;
  accent-color: var(--accent);
}

.forgot-link {
  color: var(--accent);
  text-decoration: none;
  font-size: 0.9em;
}

.forgot-link:hover {
  text-decoration: underline;
}

/* 提示框 */
.alert {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 15px;
  font-size: 0.9em;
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

.alert-info {
  background: rgba(0,212,255,0.1);
  color: var(--accent);
  border: 1px solid rgba(0,212,255,0.3);
  justify-content: center;
}

.alert-icon {
  font-size: 1.1em;
}

/* 按钮 */
.btn-block {
  width: 100%;
  padding: 14px;
  font-size: 1em;
}

.btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.spinner {
  display: inline-block;
  width: 18px;
  height: 18px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* 切换提示 */
.switch-mode {
  text-align: center;
  margin-top: 20px;
  color: var(--text2);
  font-size: 0.9em;
}

.switch-mode a {
  color: var(--accent);
  text-decoration: none;
}

.switch-mode a:hover {
  text-decoration: underline;
}

/* 底部 */
.login-footer {
  margin-top: 25px;
  text-align: center;
  font-size: 0.8em;
  color: var(--text2);
}

.login-footer a {
  color: var(--accent);
  text-decoration: none;
}

.login-footer a:hover {
  text-decoration: underline;
}
</style>
