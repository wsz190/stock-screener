<template>
  <div>
    <!-- 筛选条件 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">🎯 条件筛选</div>
        <div style="display:flex;gap:10px">
          <button class="btn btn-secondary" @click="resetFilters">🔄 重置</button>
          <button class="btn btn-primary" @click="doScan" :disabled="loading">
            {{ loading ? '扫描中...' : '🔍 开始筛选' }}
          </button>
        </div>
      </div>

      <div class="filter-bar">
        <span class="filter-label">均线:</span>
        <span v-for="f in maFilters" :key="f.id"
          class="filter-chip" :class="{ active: filters[f.id] }"
          @click="toggleFilter(f.id)">{{ f.label }}</span>
      </div>

      <div class="filter-bar">
        <span class="filter-label">指标:</span>
        <span v-for="f in indFilters" :key="f.id"
          class="filter-chip" :class="{ active: filters[f.id] }"
          @click="toggleFilter(f.id)">{{ f.label }}</span>
      </div>

      <div class="filter-bar">
        <span class="filter-label">形态:</span>
        <span v-for="f in patFilters" :key="f.id"
          class="filter-chip" :class="{ active: filters[f.id] }"
          @click="toggleFilter(f.id)">{{ f.label }}</span>
      </div>

      <!-- 已选条件提示 -->
      <div v-if="activeFilterCount > 0" class="active-filters-tip">
        已选 {{ activeFilterCount }} 个条件
      </div>
    </div>

    <!-- 结果列表 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">
          📋 筛选结果
          <span v-if="results.length" class="result-count">(共 {{ results.length }} 只)</span>
        </div>
        <div v-if="results.length" class="page-size-select">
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

      <!-- 加载中 -->
      <div v-if="loading" class="loading-wrap">
        <div class="spinner"></div>
        <span>扫描中，请稍候...</span>
      </div>

      <!-- 结果列表 -->
      <div v-else-if="results.length">
        <div class="stock-item" v-for="(stock, idx) in displayData" :key="stock.code"
          @click="$emit('analyze', stock.code)">
          <div class="row-num">{{ (currentPage - 1) * pageSize + idx + 1 }}</div>
          <div class="stock-info">
            <div class="stock-name">{{ stock.name }} <span class="stock-code">{{ stock.code }}</span></div>
          </div>
          <div class="stock-tags">
            <span v-if="stock.double_gold" class="tag tag-gold">✨双金</span>
            <span v-if="stock.bull_arrangement" class="tag tag-green">多头</span>
            <span v-if="stock.volume_ratio >= 1.5" class="tag tag-orange">放量</span>
          </div>
          <div class="stock-price">
            <div class="stock-price-val">¥{{ stock.price?.toFixed(2) }}</div>
            <div class="stock-price-chg" :class="stock.change_pct >= 0 ? 'up' : 'down'">
              {{ stock.change_pct >= 0 ? '+' : '' }}{{ stock.change_pct?.toFixed(2) }}%
            </div>
          </div>
          <div class="row-score" :class="getScoreClass(stock.score)">{{ stock.score }}</div>
          <button class="btn btn-sm btn-primary" @click.stop="$emit('analyze', stock.code)">详情</button>
        </div>

        <!-- 分页 -->
        <div v-if="totalPages > 1" class="pagination">
          <button class="btn btn-sm" :disabled="currentPage === 1" @click="currentPage = 1">首页</button>
          <button class="btn btn-sm" :disabled="currentPage === 1" @click="currentPage--">上一页</button>
          <span class="page-info">第 {{ currentPage }} / {{ totalPages }} 页</span>
          <button class="btn btn-sm" :disabled="currentPage === totalPages" @click="currentPage++">下一页</button>
          <button class="btn btn-sm" :disabled="currentPage === totalPages" @click="currentPage = totalPages">末页</button>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-else class="empty-wrap">
        <div class="empty-icon">🔍</div>
        <p>{{ hasScanned ? '没有符合条件的股票' : '选择条件后点击开始筛选' }}</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { api } from '../api'

const emit = defineEmits(['analyze'])

const loading = ref(false)
const hasScanned = ref(false)
const results = ref([])
const currentPage = ref(1)
const pageSize = ref(10)

const filters = reactive({
  above_ma5: false,
  above_ma10: false,
  above_ma20: false,
  above_ma60: false,
  above_ma250: false,
  double_gold: false,
  bull_arrangement: false,
  kdj_gold_cross: false,
  macd_gold_cross: false,
  n_pattern: false,
  n_pattern_strong: false
})

const maFilters = [
  { id: 'above_ma5', label: '站上MA5' },
  { id: 'above_ma10', label: '站上MA10' },
  { id: 'above_ma20', label: '站上MA20' },
  { id: 'above_ma60', label: '站上MA60' },
  { id: 'above_ma250', label: '站上年线' }
]

const indFilters = [
  { id: 'kdj_gold_cross', label: 'KDJ金叉' },
  { id: 'macd_gold_cross', label: 'MACD金叉' },
  { id: 'double_gold', label: '✨双金信号' },
  { id: 'bull_arrangement', label: '多头排列' }
]

const patFilters = [
  { id: 'n_pattern', label: 'N字结构' },
  { id: 'n_pattern_strong', label: '🔥强势N字' }
]

const activeFilterCount = computed(() =>
  Object.values(filters).filter(Boolean).length
)

const totalPages = computed(() =>
  results.value.length === 0 ? 1 : Math.ceil(results.value.length / pageSize.value)
)

const displayData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return results.value.slice(start, start + pageSize.value)
})

watch(pageSize, () => { currentPage.value = 1 })

const toggleFilter = (id) => {
  filters[id] = !filters[id]
}

const resetFilters = () => {
  Object.keys(filters).forEach(k => filters[k] = false)
  results.value = []
  hasScanned.value = false
  currentPage.value = 1
}

const getScoreClass = (score) => {
  if (score >= 70) return 'high'
  if (score >= 50) return 'mid'
  return 'low'
}

const doScan = async () => {
  loading.value = true
  currentPage.value = 1
  try {
    // 构建 filters 对象，只传 true 的条件
    const activeFilters = {}
    Object.entries(filters).forEach(([k, v]) => {
      if (v) activeFilters[k] = true
    })
    
    // 调用scan接口，传入filters
    const result = await api.scan(activeFilters, 200)
    results.value = (result.results || []).sort((a, b) => b.score - a.score)
    hasScanned.value = true
  } catch (e) {
    console.error('扫描失败:', e)
    alert('扫描失败: ' + e.message)
  } finally {
    loading.value = false
  }
}

// 默认筛选条件：站上MA60 + 多头排列
const setDefaultFilters = () => {
  filters.above_ma60 = true
  filters.bull_arrangement = true
}

// 首次加载自动扫描
onMounted(() => {
  setDefaultFilters()
  doScan()
})
</script>

<style scoped>
.filter-label {
  color: var(--text2);
  margin-right: 10px;
  white-space: nowrap;
}

.active-filters-tip {
  margin-top: 10px;
  padding: 6px 12px;
  background: rgba(0,212,255,0.1);
  border: 1px solid var(--accent);
  border-radius: 6px;
  color: var(--accent);
  font-size: 0.85em;
  display: inline-block;
}

.result-count {
  font-size: 0.85em;
  color: var(--text2);
  font-weight: normal;
  margin-left: 6px;
}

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
  gap: 12px;
  padding: 12px;
  background: rgba(0,0,0,0.15);
  border-radius: 8px;
  margin-bottom: 8px;
  transition: all 0.2s;
}

.stock-item:hover {
  background: rgba(0,212,255,0.08);
}

.row-num {
  width: 24px;
  text-align: center;
  color: var(--text2);
  font-weight: bold;
  font-size: 0.85em;
  flex-shrink: 0;
}

.stock-info {
  min-width: 0;
}

.stock-name {
  font-weight: bold;
  white-space: nowrap;
}

.stock-code {
  font-size: 0.8em;
  color: var(--text2);
  font-weight: normal;
  margin-left: 6px;
}

.stock-tags {
  display: flex;
  gap: 4px;
  flex-wrap: nowrap;
  flex: 1;
}

.stock-price {
  text-align: right;
  flex-shrink: 0;
  min-width: 60px;
}

.stock-price-val { font-weight: bold; font-size: 0.95em; }
.stock-price-chg { font-size: 0.8em; }
.stock-price-chg.up { color: var(--red); }
.stock-price-chg.down { color: var(--green); }

.row-score {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  font-weight: bold;
  font-size: 0.85em;
  flex-shrink: 0;
}
.row-score.high { background: rgba(74,222,128,0.15); color: var(--green); }
.row-score.mid { background: rgba(0,212,255,0.15); color: var(--accent); }
.row-score.low { background: rgba(248,113,113,0.15); color: var(--red); }

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 10px;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
}

.page-info {
  padding: 0 15px;
  font-size: 0.9em;
}

.loading-wrap, .empty-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 50px;
  color: var(--text2);
}

.empty-icon { font-size: 2.5em; margin-bottom: 10px; }
</style>
