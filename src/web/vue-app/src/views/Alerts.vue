<template>
  <div>
    <!-- 异动统计面板 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">🔴 异动监控面板</div>
        <div style="display:flex;gap:10px;align-items:center">
          <label class="auto-refresh-toggle">
            <input type="checkbox" v-model="autoRefresh" @change="toggleAutoRefresh">
            <span>自动刷新(30秒)</span>
          </label>
          <button class="btn btn-sm btn-primary" @click="loadAlerts" :disabled="loading">
            <span v-if="loading" class="spinner-mini"></span>
            <span v-else>🔄 刷新</span>
          </button>
        </div>
      </div>
      <div class="stats-panel">
        <div class="stat-item" :class="{ active: activeTab === 'all' }" @click="changeTab('all')">
          <div class="stat-num">{{ alertStats.total }}</div>
          <div class="stat-label">实时异动</div>
        </div>
        <div class="stat-item" :class="{ active: activeTab === 'limit' }" @click="changeTab('limit')">
          <div class="stat-num red">{{ alertStats.limit }}</div>
          <div class="stat-label">🔥 涨停板</div>
        </div>
        <div class="stat-item" :class="{ active: activeTab === 'strong' }" @click="changeTab('strong')">
          <div class="stat-num orange">{{ alertStats.strong }}</div>
          <div class="stat-label">🚀 强势股</div>
        </div>
        <div class="stat-item" :class="{ active: activeTab === 'fast' }" @click="changeTab('fast')">
          <div class="stat-num green">{{ alertStats.fast }}</div>
          <div class="stat-label">💹 涨幅3%+</div>
        </div>
        <div class="stat-item" :class="{ active: activeTab === 'surge' }" @click="changeTab('surge')">
          <div class="stat-num purple">{{ alertStats.surge }}</div>
          <div class="stat-label">⚡ 暴涨7%+</div>
        </div>
        <div class="stat-item" :class="{ active: activeTab === 'falling' }" @click="changeTab('falling')">
          <div class="stat-num red">{{ alertStats.falling }}</div>
          <div class="stat-label">📉 暴跌3%+</div>
        </div>
      </div>
    </div>

    <!-- 股票列表 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">{{ tabTitle }} ({{ currentList.length }}只)</div>
        <div v-if="currentList.length" class="page-size-select">
          <span>每页</span>
          <select v-model.number="pageSize" class="page-select">
            <option :value="5">5条</option>
            <option :value="10">10条</option>
            <option :value="20">20条</option>
            <option :value="30">30条</option>
            <option :value="50">50条</option>
          </select>
        </div>
      </div>

      <div v-if="loading" class="loading-wrap">
        <div class="spinner"></div>
        <span>实时扫描全市场{{ totalStocks }}只股票...</span>
      </div>

      <div v-else-if="currentList.length">
        <div class="stock-item" v-for="(stock, idx) in displayData" :key="stock.code"
          @click="$emit('analyze', stock.code)">
          <div class="row-num">{{ (currentPage - 1) * pageSize + idx + 1 }}</div>
          <div class="stock-info">
            <div class="stock-name">
              {{ stock.name }}
              <span class="stock-code">{{ stock.code }}</span>
            </div>
          </div>
          <div class="stock-price">
            <div class="stock-price-val">¥{{ stock.price?.toFixed(2) }}</div>
            <div class="stock-price-chg" :class="stock.change_pct >= 0 ? 'up' : 'down'">
              {{ stock.change_pct >= 0 ? '+' : '' }}{{ stock.change_pct?.toFixed(2) }}%
            </div>
          </div>
          <div class="row-score" :class="getScoreClass(stock.change_pct)">{{ getScoreText(stock.change_pct) }}</div>
          <button class="btn btn-sm btn-primary" @click.stop="$emit('analyze', stock.code)">详情</button>
        </div>

        <div v-if="totalPages > 1" class="pagination">
          <button class="btn btn-sm" :disabled="currentPage === 1" @click="currentPage = 1">首页</button>
          <button class="btn btn-sm" :disabled="currentPage === 1" @click="currentPage--">上一页</button>
          <span class="page-info">第 {{ currentPage }} / {{ totalPages }} 页</span>
          <button class="btn btn-sm" :disabled="currentPage === totalPages" @click="currentPage++">下一页</button>
          <button class="btn btn-sm" :disabled="currentPage === totalPages" @click="currentPage = totalPages">末页</button>
        </div>
      </div>

      <div v-else class="empty-wrap">
        <div class="empty-icon">📊</div>
        <p>暂无数据，点击刷新按钮获取最新异动</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'

const emit = defineEmits(['analyze'])

const loading = ref(false)
const activeTab = ref('all')
const currentPage = ref(1)
const pageSize = ref(10)
const totalStocks = ref(0)
const autoRefresh = ref(true)
let refreshTimer = null
let rawData = []

const stockData = ref([])
const alertStats = reactive({ total: 0, limit: 0, strong: 0, fast: 0, surge: 0, falling: 0 })

const tabNames = {
  all: '📊 实时异动',
  limit: '🔥 涨停板(>=10%)',
  strong: '🚀 强势股(5-10%)',
  fast: '💹 涨幅3%+',
  surge: '⚡ 暴涨7%+',
  falling: '📉 暴跌3%+'
}

const tabTitle = computed(() => tabNames[activeTab.value] || '股票列表')

const tabFilters = {
  all: s => s.change_pct >= 5 || s.change_pct <= -5,
  limit: s => s.change_pct >= 9.9,
  strong: s => s.change_pct >= 5 && s.change_pct < 9.9,
  fast: s => s.change_pct >= 3 && s.change_pct < 5,
  surge: s => s.change_pct >= 7,
  falling: s => s.change_pct <= -3
}

const currentList = computed(() => {
  const filterFn = tabFilters[activeTab.value]
  return stockData.value.filter(filterFn)
})

const totalPages = computed(() =>
  Math.max(1, Math.ceil(currentList.value.length / pageSize.value))
)

const displayData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return currentList.value.slice(start, start + pageSize.value)
})

watch(activeTab, () => { currentPage.value = 1 })
watch(pageSize, () => { currentPage.value = 1 })

const changeTab = (tab) => { activeTab.value = tab }

const getScoreClass = (pct) => {
  if (pct >= 9.9) return 'score-limit'
  if (pct >= 5) return 'score-strong'
  if (pct >= 3) return 'score-fast'
  if (pct <= -3) return 'score-fall'
  return 'score-normal'
}

const getScoreText = (pct) => {
  if (pct >= 9.9) return '涨停'
  if (pct >= 7) return '暴涨'
  if (pct >= 5) return '强势'
  if (pct >= 3) return '较快'
  if (pct <= -3) return '暴跌'
  return '异动'
}

const stopAutoRefresh = () => {
  if (refreshTimer) { clearInterval(refreshTimer); refreshTimer = null }
}

const startAutoRefresh = () => {
  stopAutoRefresh()
  if (autoRefresh.value) {
    refreshTimer = setInterval(loadAlerts, 30000)
  }
}

const toggleAutoRefresh = () => {
  if (autoRefresh.value) startAutoRefresh()
  else stopAutoRefresh()
}

const loadAlerts = async () => {
  loading.value = true
  currentPage.value = 1
  try {
    const result = await api.realtimeScan({}, 5000)
    rawData = result.results || []
    stockData.value = rawData.sort((a, b) => b.change_pct - a.change_pct)
    totalStocks.value = result.total

    alertStats.total = rawData.filter(tabFilters.all).length
    alertStats.limit = rawData.filter(tabFilters.limit).length
    alertStats.strong = rawData.filter(tabFilters.strong).length
    alertStats.fast = rawData.filter(tabFilters.fast).length
    alertStats.surge = rawData.filter(tabFilters.surge).length
    alertStats.falling = rawData.filter(tabFilters.falling).length
  } catch (e) {
    console.error('加载失败:', e)
  } finally {
    loading.value = false
    startAutoRefresh()
  }
}

onMounted(loadAlerts)
onBeforeUnmount(stopAutoRefresh)
</script>

<style scoped>
.auto-refresh-toggle {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.85em;
  color: var(--text2);
  cursor: pointer;
}
.auto-refresh-toggle input { accent-color: var(--accent); }

.stats-panel {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 10px;
}

.stat-item {
  background: rgba(0,0,0,0.2);
  border-radius: 12px;
  padding: 15px 10px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  border: 2px solid transparent;
}
.stat-item:hover { background: rgba(0,0,0,0.3); }
.stat-item.active { border-color: var(--accent); background: rgba(0,212,255,0.1); }

.stat-num {
  font-size: 1.6em;
  font-weight: bold;
}
.stat-num.red { color: var(--red); }
.stat-num.orange { color: var(--orange); }
.stat-num.green { color: var(--green); }
.stat-num.purple { color: var(--purple); }
.stat-label { font-size: 0.75em; color: var(--text2); margin-top: 5px; }

.page-size-select {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.9em;
  color: var(--text2);
}
.page-select {
  padding: 6px 10px;
  background: rgba(0,0,0,0.2);
  border: 1px solid var(--border);
  border-radius: 6px;
  color: var(--text);
  cursor: pointer;
}

.stock-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: rgba(0,0,0,0.15);
  border-radius: 8px;
  margin-bottom: 6px;
  cursor: pointer;
  transition: all 0.2s;
}
.stock-item:hover { background: rgba(0,212,255,0.08); }

.row-num {
  width: 24px;
  text-align: center;
  color: var(--text2);
  font-weight: bold;
  font-size: 0.85em;
  flex-shrink: 0;
}

.stock-info { flex: 1; min-width: 0; }
.stock-name {
  font-weight: bold;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.stock-code {
  font-size: 0.8em;
  color: var(--text2);
  font-weight: normal;
  margin-left: 6px;
}

.stock-price { text-align: right; flex-shrink: 0; }
.stock-price-val { font-weight: bold; font-size: 0.95em; }
.stock-price-chg { font-size: 0.8em; }
.stock-price-chg.up { color: var(--red); }
.stock-price-chg.down { color: var(--green); }

.row-score {
  width: 40px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  font-weight: bold;
  font-size: 0.75em;
  flex-shrink: 0;
}
.score-limit { background: rgba(255,0,0,0.2); color: var(--red); }
.score-strong { background: rgba(255,152,0,0.15); color: var(--orange); }
.score-fast { background: rgba(74,222,128,0.15); color: var(--green); }
.score-fall { background: rgba(248,113,113,0.15); color: var(--red); }
.score-normal { background: rgba(0,212,255,0.15); color: var(--accent); }

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 10px;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
}
.page-info { padding: 0 15px; font-size: 0.9em; }

.loading-wrap, .empty-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 50px;
  color: var(--text2);
}
.empty-icon { font-size: 2.5em; margin-bottom: 10px; }

.spinner-mini {
  width: 14px;
  height: 14px;
  border: 2px solid var(--border);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  display: inline-block;
}
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 768px) {
  .stats-panel { grid-template-columns: repeat(3, 1fr); }
}
</style>
