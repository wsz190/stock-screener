<template>
  <div>
    <!-- 均线参数 -->
    <div class="card">
      <div class="card-header"><div class="card-title">📊 均线参数配置</div></div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:15px;margin-top:15px">
        <div class="filter-group">
          <span class="filter-label">MA5:</span>
          <input type="number" v-model="config.ma5" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">MA10:</span>
          <input type="number" v-model="config.ma10" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">MA20:</span>
          <input type="number" v-model="config.ma20" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">MA60:</span>
          <input type="number" v-model="config.ma60" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">MA120:</span>
          <input type="number" v-model="config.ma120" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">MA250:</span>
          <input type="number" v-model="config.ma250" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
      </div>
    </div>

    <!-- KDJ参数 -->
    <div class="card">
      <div class="card-header"><div class="card-title">📉 KDJ参数配置</div></div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:15px;margin-top:15px">
        <div class="filter-group">
          <span class="filter-label">周期:</span>
          <input type="number" v-model="config.kdjPeriod" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">K平滑:</span>
          <input type="number" v-model="config.kdjK" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">D平滑:</span>
          <input type="number" v-model="config.kdjD" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
      </div>
    </div>

    <!-- MACD参数 -->
    <div class="card">
      <div class="card-header"><div class="card-title">📊 MACD参数配置</div></div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:15px;margin-top:15px">
        <div class="filter-group">
          <span class="filter-label">快线:</span>
          <input type="number" v-model="config.macdFast" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">慢线:</span>
          <input type="number" v-model="config.macdSlow" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
        <div class="filter-group">
          <span class="filter-label">信号:</span>
          <input type="number" v-model="config.macdSignal" style="width:80px;padding:8px;background:rgba(0,0,0,0.2);border:1px solid var(--border);border-radius:8px;color:var(--text)">
        </div>
      </div>
    </div>

    <!-- 双金信号配置 -->
    <div class="card">
      <div class="card-header"><div class="card-title">🎯 双金信号配置</div></div>
      <div style="display:flex;gap:15px;flex-wrap:wrap;margin-top:15px">
        <span 
          v-for="opt in doubleGoldOptions" 
          :key="opt.id"
          class="filter-chip"
          :class="{ active: config[opt.id] }"
          @click="config[opt.id] = !config[opt.id]"
        >{{ opt.label }}</span>
      </div>
    </div>

    <!-- 指标开关 -->
    <div class="card">
      <div class="card-header"><div class="card-title">🏠 指标配置</div></div>
      <div style="display:flex;gap:15px;flex-wrap:wrap;margin-top:15px">
        <span 
          v-for="opt in indicatorOptions" 
          :key="opt.id"
          class="filter-chip"
          :class="{ active: config[opt.id] }"
          @click="config[opt.id] = !config[opt.id]"
        >{{ opt.label }}</span>
      </div>
    </div>

    <button class="btn btn-primary" style="margin-top:10px" @click="saveConfig">💾 保存配置</button>
  </div>
</template>

<script setup>
import { reactive, onMounted } from 'vue'

const config = reactive({
  ma5: 5,
  ma10: 10,
  ma20: 20,
  ma60: 60,
  ma120: 120,
  ma250: 250,
  kdjPeriod: 9,
  kdjK: 3,
  kdjD: 3,
  macdFast: 12,
  macdSlow: 26,
  macdSignal: 9,
  doubleZero: true,
  doubleOnly: false,
  kdjOnly: false,
  macdOnly: false,
  enableMa60: true,
  enableYear: true,
  enableDouble: true,
  enableStopLoss: true,
  enableNPattern: false,
  enablePierce: false
})

const doubleGoldOptions = [
  { id: 'doubleZero', label: '双金在零轴上（最严格）' },
  { id: 'doubleOnly', label: '双金信号（不考虑零轴）' },
  { id: 'kdjOnly', label: '仅KDJ金叉' },
  { id: 'macdOnly', label: '仅MACD金叉' }
]

const indicatorOptions = [
  { id: 'enableMa60', label: '启用60日线战法' },
  { id: 'enableYear', label: '启用年线战法' },
  { id: 'enableDouble', label: '启用双金信号' },
  { id: 'enableStopLoss', label: '启用止损预警' },
  { id: 'enableNPattern', label: '启用N字结构' },
  { id: 'enablePierce', label: '启用一阳穿三线' }
]

const saveConfig = () => {
  localStorage.setItem('stockScreenerConfig', JSON.stringify(config))
  alert('配置已保存')
}

onMounted(() => {
  const saved = localStorage.getItem('stockScreenerConfig')
  if (saved) {
    Object.assign(config, JSON.parse(saved))
  }
})
</script>

<style scoped>
.filter-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-label {
  font-size: 0.85em;
  color: var(--text2);
}
</style>
