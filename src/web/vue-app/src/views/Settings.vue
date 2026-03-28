<template>
  <div>
    <div class="card">
      <div class="card-header"><div class="card-title">⚙️ 基本设置</div></div>
      <div class="settings-row">
        <span>深色主题</span>
        <label class="toggle">
          <input type="checkbox" v-model="settings.darkTheme" checked>
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="settings-row">
        <span>声音提醒</span>
        <label class="toggle">
          <input type="checkbox" v-model="settings.soundAlert">
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="settings-row">
        <span>桌面通知</span>
        <label class="toggle">
          <input type="checkbox" v-model="settings.desktopNotify">
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="settings-row" style="border-bottom:none">
        <span>自动刷新（30秒）</span>
        <label class="toggle">
          <input type="checkbox" v-model="settings.autoRefresh" checked>
          <span class="toggle-slider"></span>
        </label>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><div class="card-title">🔔 通知设置</div></div>
      <div class="settings-row">
        <span>双金信号提醒</span>
        <label class="toggle">
          <input type="checkbox" v-model="settings.doubleGoldAlert" checked>
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="settings-row">
        <span>站上60日线提醒</span>
        <label class="toggle">
          <input type="checkbox" v-model="settings.ma60Alert" checked>
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="settings-row">
        <span>止损预警提醒</span>
        <label class="toggle">
          <input type="checkbox" v-model="settings.stopLossAlert" checked>
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="settings-row" style="border-bottom:none">
        <span>放量异动提醒</span>
        <label class="toggle">
          <input type="checkbox" v-model="settings.volumeAlert" checked>
          <span class="toggle-slider"></span>
        </label>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><div class="card-title">📊 数据设置</div></div>
      <div class="settings-row">
        <span>显示价格精度</span>
        <select v-model="settings.pricePrecision" class="filter-select">
          <option value="2">2位小数</option>
          <option value="3">3位小数</option>
        </select>
      </div>
      <div class="settings-row" style="border-bottom:none">
        <span>默认筛选数量</span>
        <select v-model="settings.defaultLimit" class="filter-select">
          <option value="50">50条</option>
          <option value="100">100条</option>
          <option value="200">200条</option>
        </select>
      </div>
    </div>

    <button class="btn btn-primary" style="margin-top:10px" @click="saveSettings">💾 保存设置</button>
  </div>
</template>

<script setup>
import { reactive, onMounted } from 'vue'

const settings = reactive({
  darkTheme: true,
  soundAlert: true,
  desktopNotify: false,
  autoRefresh: true,
  doubleGoldAlert: true,
  ma60Alert: true,
  stopLossAlert: true,
  volumeAlert: true,
  pricePrecision: '2',
  defaultLimit: '50'
})

const saveSettings = () => {
  localStorage.setItem('stockScreenerSettings', JSON.stringify(settings))
  alert('设置已保存')
}

onMounted(() => {
  const saved = localStorage.getItem('stockScreenerSettings')
  if (saved) {
    Object.assign(settings, JSON.parse(saved))
  }
})
</script>

<style scoped>
.settings-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}

.toggle {
  position: relative;
  width: 44px;
  height: 24px;
  display: inline-block;
}

.toggle input {
  display: none;
}

.toggle-slider {
  position: absolute;
  cursor: pointer;
  inset: 0;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  transition: 0.3s;
}

.toggle-slider::before {
  content: '';
  position: absolute;
  height: 18px;
  width: 18px;
  left: 3px;
  bottom: 3px;
  background: #fff;
  border-radius: 50%;
  transition: 0.3s;
}

.toggle input:checked + .toggle-slider {
  background: var(--accent);
}

.toggle input:checked + .toggle-slider::before {
  transform: translateX(20px);
}
</style>
