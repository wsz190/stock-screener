<template>
  <div>
    <div class="card">
      <div class="card-header">
        <div class="card-title">⭐ 我的自选股 ({{ stocks.length }}只)</div>
        <div style="display:flex;gap:10px;align-items:center">
          <input
            type="text"
            v-model="newCode"
            placeholder="输入股票代码"
            class="code-input"
            @keyup.enter="addStock"
          >
          <button class="btn btn-primary" @click="addStock" :disabled="adding">
            {{ adding ? '验证中...' : '➕ 添加' }}
          </button>
          <button class="btn btn-secondary" @click="loadStocks" :disabled="loading">🔄 刷新</button>
        </div>
      </div>

      <div v-if="loading" class="loading-wrap">
        <div class="spinner"></div>
        <span>加载中...</span>
      </div>

      <div v-else-if="stocks.length">
        <div
          v-for="stock in stocks"
          :key="stock.code"
          class="stock-item"
          @click="$emit('analyze', stock.code)"
        >
          <div class="stock-name">{{ stock.quote?.name }} <span class="stock-code">{{ stock.code }}</span></div>
          <div class="stock-tags">
            <span v-if="stock.indicators?.['双金信号']" class="tag tag-gold">✨双金</span>
            <span v-if="stock.indicators?.['多头排列']" class="tag tag-green">多头</span>
            <span v-if="stock.indicators?.volume_ratio >= 1.5" class="tag tag-orange">放量</span>
          </div>
          <div class="stock-price">
            <span class="price-val">¥{{ stock.quote?.price?.toFixed(2) }}</span>
            <span class="price-chg" :class="stock.quote?.change_pct >= 0 ? 'up' : 'down'">
              {{ stock.quote?.change_pct >= 0 ? '+' : '' }}{{ stock.quote?.change_pct?.toFixed(2) }}%
            </span>
          </div>
          <button class="btn-delete" @click.stop="removeStock(stock.code)">✕</button>
        </div>
      </div>

      <div v-else class="empty-wrap">
        <div class="empty-icon">⭐</div>
        <p>暂无自选股，输入股票代码添加</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api'

const emit = defineEmits(['analyze'])

const loading = ref(false)
const adding = ref(false)
const stocks = ref([])
const newCode = ref('')
const watchlist = ref([])

const getScoreTagClass = (score) => {
  if (!score) return 'tag-blue'
  if (score >= 70) return 'tag-green'
  if (score < 30) return 'tag-red'
  return 'tag-blue'
}

const loadStocks = async () => {
  if (!watchlist.value.length) {
    stocks.value = []
    return
  }
  loading.value = true
  try {
    const results = await Promise.all(
      watchlist.value.map(code => api.analyze(code).catch(() => null))
    )
    stocks.value = results.filter(r => r).map(r => ({
      code: r.quote?.code || r.quote?.code,
      ...r
    }))
  } catch (e) {
    console.error('加载自选股失败:', e)
  } finally {
    loading.value = false
  }
}

const addStock = async () => {
  const code = newCode.value.trim()
  if (!code) return
  if (watchlist.value.includes(code)) {
    alert('已在自选股中')
    return
  }
  adding.value = true
  try {
    await api.getQuote(code)
    watchlist.value.push(code)
    localStorage.setItem('watchlist', JSON.stringify(watchlist.value))
    await loadStocks()
    newCode.value = ''
  } catch (e) {
    alert('股票代码无效，请检查')
  } finally {
    adding.value = false
  }
}

const removeStock = (code) => {
  watchlist.value = watchlist.value.filter(c => c !== code)
  localStorage.setItem('watchlist', JSON.stringify(watchlist.value))
  stocks.value = stocks.value.filter(s => s.code !== code)
}

onMounted(() => {
  watchlist.value = JSON.parse(localStorage.getItem('watchlist') || '["002459","300750","600519","300827"]')
  loadStocks()
})
</script>

<style scoped>
.code-input {
  width: 120px;
  padding: 8px 12px;
  background: rgba(0,0,0,0.2);
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text);
}

.code-input:focus {
  outline: none;
  border-color: var(--accent);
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

.stock-name {
  font-weight: bold;
  white-space: nowrap;
  flex-shrink: 0;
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
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.price-val {
  font-weight: bold;
  font-size: 0.95em;
}

.price-chg {
  font-size: 0.85em;
  padding: 2px 6px;
  border-radius: 4px;
}
.price-chg.up { color: var(--red); background: rgba(255,0,0,0.1); }
.price-chg.down { color: var(--green); background: rgba(0,255,0,0.1); }

.btn-delete {
  width: 28px;
  height: 28px;
  border: none;
  background: rgba(255,255,255,0.1);
  color: var(--text2);
  border-radius: 6px;
  cursor: pointer;
  font-size: 1em;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: all 0.2s;
}

.btn-delete:hover {
  background: rgba(255,0,0,0.2);
  color: var(--red);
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
