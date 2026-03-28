<template>
  <div>
    <!-- 策略卡片 -->
    <div class="grid grid-2">
      <div class="card strategy-card" 
        v-for="s in strategies" :key="s.type"
        :class="{ running: currentStrategy === s.type }"
        @click="runStrategy(s.type)">
        <div class="card-header" style="padding:0;border:none">
          <div class="card-title">{{ s.title }} <span class="tag" :class="s.tagClass">{{ s.tag }}</span></div>
        </div>
        <div class="strategy-desc">{{ s.desc }}</div>
        <div class="strategy-tags">
          <span v-for="t in s.conditions" :key="t" class="tag tag-blue">{{ t }}</span>
        </div>
        <div style="margin-top:15px">
          <button class="btn btn-sm" :class="s.btnClass" @click.stop="runStrategy(s.type)" :disabled="loading">
            {{ loading && currentStrategy === s.type ? '扫描中...' : '▶ 运行策略' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 策略结果 -->
    <div class="card" v-if="loading || results.length > 0 || hasRun">
      <div class="card-header">
        <div class="card-title">
          📋 策略结果
          <span v-if="results.length" class="result-count">(共 {{ results.length }} 只)</span>
        </div>
        <div style="display:flex;gap:10px;align-items:center">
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
          <button v-if="results.length" class="btn btn-sm btn-secondary" @click="clearResults">清除</button>
        </div>
      </div>

      <div v-if="loading" class="loading-wrap">
        <div class="spinner"></div>
        <span>扫描中，请稍候...</span>
      </div>

      <div v-else-if="results.length">
        <div class="stock-item" v-for="(stock, idx) in displayData" :key="stock.code"
          @click="$emit('analyze', stock.code)">
          <div class="row-num">{{ (currentPage - 1) * pageSize + idx + 1 }}</div>
          <div class="stock-info">
            <div class="stock-name">{{ stock.name }} <span class="stock-code">{{ stock.code }}</span></div>
            <div class="stock-tags">
              <span v-if="stock.double_gold" class="tag tag-gold">✨双金</span>
              <span v-if="stock.bull_arrangement" class="tag tag-green">✅多头</span>
              <span v-if="stock.volume_ratio >= 1.5" class="tag tag-orange">📈放量</span>
              <span v-if="stock.limit_up" class="tag tag-red">🔥涨停</span>
              <span v-if="stock.above_ma60" class="tag tag-blue">站上60日</span>
            </div>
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

      <div v-else class="empty-wrap">
        <div class="empty-icon">🔍</div>
        <p>没有符合该策略的股票</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { api } from '../api'

const emit = defineEmits(['analyze'])

const loading = ref(false)
const hasRun = ref(false)
const results = ref([])
const currentStrategy = ref('')
const currentPage = ref(1)
const pageSize = ref(10)

const strategies = [
  {
    type: 'aggressive',
    title: '⚡ 激进型',
    tag: '短线',
    tagClass: 'tag-orange',
    desc: '短线强势股，适合追热点',
    conditions: ['站上5/10/20日线', '放量1.5倍+', '涨幅1-10%'],
    btnClass: 'btn-primary'
  },
  {
    type: 'stable',
    title: '📈 稳健型',
    tag: '中线',
    tagClass: 'tag-green',
    desc: '中线趋势股，适合波段',
    conditions: ['站上20/60日线', '多头排列', 'MACD零轴上'],
    btnClass: 'btn-success'
  },
  {
    type: 'double_gold',
    title: '✨ 双金型',
    tag: '信号',
    tagClass: 'tag-gold',
    desc: 'KDJ+MACD双金叉，强势信号',
    conditions: ['双金信号', '零轴上方', '量比1.2+'],
    btnClass: 'btn-primary'
  },
  {
    type: 'breakout',
    title: '🚀 突破型',
    tag: '技术突破',
    tagClass: 'tag-blue',
    desc: '技术形态突破，放量上攻',
    conditions: ['MACD金叉', '放量2倍+', '均线支撑'],
    btnClass: 'btn-primary'
  }
]

const strategyFilters = {
  aggressive: { above_ma5: true, above_ma10: true, above_ma20: true, volume_ratio_min: 1.5, change_pct_min: 1, change_pct_max: 9.9 },
  stable: { above_ma20: true, above_ma60: true, bull_arrangement: true, macd_above_zero: true },
  double_gold: { double_gold: true, macd_above_zero: true, volume_ratio_min: 1.2 },
  breakout: { macd_gold_cross: true, volume_ratio_min: 2.0, above_ma5: true, above_ma10: true }
}

const totalPages = computed(() =>
  results.value.length === 0 ? 1 : Math.ceil(results.value.length / pageSize.value)
)

const displayData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return results.value.slice(start, start + pageSize.value)
})

watch(pageSize, () => { currentPage.value = 1 })

const getScoreClass = (score) => {
  if (score >= 70) return 'high'
  if (score >= 50) return 'mid'
  return 'low'
}

const clearResults = () => {
  results.value = []
  hasRun.value = false
  currentStrategy.value = ''
  currentPage.value = 1
}

const runStrategy = async (type) => {
  loading.value = true
  hasRun.value = true
  currentStrategy.value = type
  currentPage.value = 1
  results.value = []

  try {
    const filters = strategyFilters[type] || {}
    const result = await api.scan(filters, 500)
    results.value = (result.results || []).sort((a, b) => b.score - a.score)
  } catch (e) {
    console.error('策略执行失败:', e)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.strategy-card {
  cursor: pointer;
  transition: all 0.2s;
  border: 2px solid transparent;
}

.strategy-card:hover {
  border-color: var(--accent);
  background: rgba(0,212,255,0.05);
}

.strategy-card.running {
  border-color: var(--accent);
}

.strategy-desc {
  color: var(--text2);
  margin: 10px 0;
  font-size: 0.9em;
}

.strategy-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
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

.stock-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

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

.stock-tags {
  display: flex;
  gap: 4px;
  flex-wrap: nowrap;
  overflow: hidden;
}

.stock-price {
  text-align: right;
  flex-shrink: 0;
  min-width: 60px;
}

.stock-price-val {
  font-weight: bold;
  font-size: 0.95em;
}

.stock-price-chg {
  font-size: 0.8em;
}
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
</style>
