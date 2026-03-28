<template>
  <div>
    <!-- 统计卡片 -->
    <div class="stats-grid">
      <div class="stat-card stat-primary">
        <div class="stat-value" style="color:var(--accent)">{{ stats.total }}</div>
        <div class="stat-label">监控股票数</div>
      </div>
      <div class="stat-card stat-success">
        <div class="stat-value" style="color:var(--green)">{{ stats.match }}</div>
        <div class="stat-label">今日符合条件</div>
      </div>
      <div class="stat-card stat-danger">
        <div class="stat-value" style="color:var(--red)">{{ stats.alert }}</div>
        <div class="stat-label">异动提醒</div>
      </div>
      <div class="stat-card stat-orange">
        <div class="stat-value" style="color:var(--orange)">{{ stats.score }}</div>
        <div class="stat-label">平均信号评分</div>
      </div>
    </div>

    <!-- 核心指标卡片 -->
    <div class="core-card">
      <div class="core-inner">
        <div class="core-title">🎯 核心指标</div>
        <div class="core-items">
          <div class="core-item"><div class="val">{{ core.double }}</div><div class="lbl">双金信号</div></div>
          <div class="core-item"><div class="val">{{ core.day60 }}</div><div class="lbl">站上60日线</div></div>
          <div class="core-item"><div class="val">{{ core.bull }}</div><div class="lbl">多头排列</div></div>
          <div class="core-item"><div class="val">{{ core.pierce }}</div><div class="lbl">一阳穿三线</div></div>
          <div class="core-item"><div class="val">{{ core.year }}</div><div class="lbl">站上年线</div></div>
          <div class="core-item"><div class="val">{{ core.half }}</div><div class="lbl">1/2修复</div></div>
        </div>
      </div>
    </div>

    <!-- 指数 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">📊 今日市场概览</div>
        <span style="font-size:0.85em;color:var(--text3)">更新时间: {{ currentTime }}</span>
        <button class="btn btn-sm btn-secondary" @click="loadData">🔄 刷新</button>
      </div>
      <div class="indices">
        <div v-for="idx in indices" :key="idx.code" class="index-card">
          <div class="index-name">{{ idx.name }}</div>
          <div class="index-price">{{ idx.price?.toFixed(2) }}</div>
          <div class="index-chg" :class="idx.change_pct >= 0 ? 'up' : 'down'">
            {{ idx.change_pct >= 0 ? '+' : '' }}{{ idx.change_pct?.toFixed(2) }}%
          </div>
        </div>
      </div>
    </div>

    <!-- 快捷操作 -->
    <div class="card">
      <div class="card-title">⚡ 快捷操作</div>
      <div class="quick-actions">
        <div class="quick-btn primary" @click="$emit('navigate', 'screener')">
          <span class="icon">📈</span><span>全A股筛选</span>
        </div>
        <div class="quick-btn danger" @click="$emit('navigate', 'alerts')">
          <span class="icon">🔴</span><span>异动监控</span>
        </div>
        <div class="quick-btn orange" @click="$emit('navigate', 'config')">
          <span class="icon">📊</span><span>指标配置</span>
        </div>
        <div class="quick-btn success" @click="$emit('navigate', 'watchlist')">
          <span class="icon">⭐</span><span>添加自选</span>
        </div>
      </div>
    </div>

    <!-- 异动监控 & 自选股 -->
    <div class="grid grid-2">
      <div class="card">
        <div class="card-header">
          <div class="card-title">🔴 最新异动</div>
          <button class="btn btn-sm btn-primary" @click="$emit('navigate', 'alerts')">查看全部</button>
        </div>
        <div v-if="loading" class="loading"><div class="spinner"></div></div>
        <div v-else-if="alerts.length">
          <div v-for="a in alerts.slice(0, 5)" :key="a.code" class="alert-card" :style="{borderLeftColor: a.color}">
            <div class="alert-content">
              <div class="alert-title">{{ a.name }} ({{ a.code }})</div>
              <div class="alert-meta">
                <span>¥{{ a.price?.toFixed(2) }}</span>
                <span :class="a.change_pct >= 0 ? 'up' : 'down'">{{ a.change_pct >= 0 ? '+' : '' }}{{ a.change_pct?.toFixed(2) }}%</span>
              </div>
            </div>
            <div class="alert-tags">
              <span v-for="tag in a.tags" :key="tag" class="tag" :class="getTagClass(tag)">{{ tag }}</span>
            </div>
          </div>
        </div>
        <div v-else class="empty">暂无数据</div>
      </div>

      <div class="card">
        <div class="card-header">
          <div class="card-title">⭐ 我的自选股</div>
          <button class="btn btn-sm btn-secondary" @click="$emit('navigate', 'watchlist')">管理</button>
        </div>
        <div v-if="loadingWatchlist" class="loading"><div class="spinner"></div></div>
        <div v-else-if="watchlistStocks.length">
          <div v-for="s in watchlistStocks" :key="s.code" class="stock-item" @click="$emit('analyze', s.code)">
            <div class="stock-info">
              <div class="stock-name">{{ s.quote?.name }}</div>
              <div class="stock-code">{{ s.code }}</div>
            </div>
            <div class="stock-price">
              <div class="stock-price-val">¥{{ s.quote?.price?.toFixed(2) }}</div>
              <div class="stock-price-chg" :class="s.quote?.change_pct >= 0 ? 'up' : 'down'">
                {{ s.quote?.change_pct >= 0 ? '+' : '' }}{{ s.quote?.change_pct?.toFixed(2) }}%
              </div>
            </div>
            <div class="stock-tags">
              <span v-if="s.indicators?.双金信号" class="tag tag-gold">✨双金</span>
              <span v-if="s.indicators?.多头排列" class="tag tag-green">多头</span>
              <span v-if="s.indicators?.volume_ratio >= 1.5" class="tag tag-orange">放量</span>
            </div>
          </div>
        </div>
        <div v-else class="empty">暂无自选股</div>
      </div>
    </div>

    <!-- 强势股 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">🔥 今日强势股 TOP10</div>
        <button class="btn btn-sm btn-secondary" @click="loadTopStocks">更多</button>
      </div>
      <div v-if="loadingTop" class="loading"><div class="spinner"></div></div>
      <div v-else-if="topStocks.length">
        <div v-for="(s, i) in topStocks" :key="s.code" class="stock-item">
          <div class="stock-rank" :class="i < 3 ? 'gold' : ''">{{ i + 1 }}</div>
          <div class="stock-info">
            <div class="stock-name">{{ s.name }}</div>
            <div class="stock-code">{{ s.code }}</div>
          </div>
          <div class="stock-price">
            <div class="stock-price-val">¥{{ s.price?.toFixed(2) }}</div>
            <div class="stock-price-chg up">+{{ s.change_pct?.toFixed(2) }}%</div>
          </div>
          <div class="stock-score" :class="'score-' + getScoreClass(s.score)">评分{{ s.score }}</div>
        </div>
      </div>
      <div v-else class="empty">暂无数据</div>
    </div>

    <!-- 选股统计 -->
    <div class="card">
      <div class="card-header"><div class="card-title">📈 选股统计</div></div>
      <div class="stats-grid" style="margin-bottom:0">
        <div class="stat-card"><div class="stat-value">{{ stat.day60 }}</div><div class="stat-label">站上60日线</div></div>
        <div class="stat-card"><div class="stat-value">{{ stat.double }}</div><div class="stat-label">双金信号</div></div>
        <div class="stat-card"><div class="stat-value">{{ stat.bull }}</div><div class="stat-label">多头排列</div></div>
        <div class="stat-card"><div class="stat-value">{{ stat.year }}</div><div class="stat-label">站上年线</div></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, inject } from 'vue'
import { api } from '../api'

const emit = defineEmits(['navigate', 'analyze'])

const loading = ref(false)
const loadingWatchlist = ref(false)
const loadingTop = ref(false)
const currentTime = ref('')

const stats = reactive({ total: 200, match: 0, alert: 0, score: 0 })
const core = reactive({ double: 0, day60: 0, bull: 0, pierce: 0, year: 0, half: 0 })
const stat = reactive({ day60: 0, double: 0, bull: 0, year: 0 })
const indices = ref([])
const alerts = ref([])
const watchlistStocks = ref([])
const topStocks = ref([])

const updateTime = () => {
  currentTime.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
}

const getTagClass = (tag) => {
  if (tag.includes('双金')) return 'tag-gold'
  if (tag.includes('多头')) return 'tag-green'
  if (tag.includes('放量')) return 'tag-orange'
  return 'tag-blue'
}

const getScoreClass = (score) => {
  if (score >= 70) return 'high'
  if (score >= 50) return 'mid'
  return 'low'
}

const loadData = async () => {
  loading.value = true
  try {
    // 加载指数
    const idxCodes = ['000001', '399001', '000300', '000016', '000688', '399006']
    const idxNames = ['上证指数', '深证成指', '沪深300', '上证50', '科创50', '创业板指']
    const idxResults = await Promise.all(idxCodes.map(c => api.getQuote(c).catch(() => null)))
    indices.value = idxResults.map((r, i) => r ? { ...r, name: idxNames[i] } : { code: idxCodes[i], name: idxNames[i], price: 0, change_pct: 0 })

    // 加载异动
    const alertResult = await api.scan({}, 20)
    alerts.value = (alertResult.results || []).map(s => ({
      ...s,
      color: s.change_pct >= 5 ? 'var(--red)' : s.double_gold ? 'var(--gold)' : 'var(--accent)',
      tags: [
        s.double_gold ? '双金信号' : null,
        s.bull_arrangement ? '多头排列' : null,
        s.volume_ratio >= 1.5 ? '放量异动' : null
      ].filter(Boolean)
    }))

    // 统计
    stats.match = alerts.value.length
    stats.alert = alerts.value.filter(a => a.double_gold || a.change_pct >= 5).length
    stats.score = alerts.value.length ? Math.round(alerts.value.reduce((sum, a) => sum + a.score, 0) / alerts.value.length) : 0

    // 核心指标统计
    core.double = alerts.value.filter(a => a.double_gold).length
    core.day60 = alerts.value.filter(a => a.above_ma60).length
    core.bull = alerts.value.filter(a => a.bull_arrangement).length

    stat.double = core.double
    stat.day60 = core.day60
    stat.bull = core.bull

  } finally {
    loading.value = false
  }
}

const loadWatchlist = async () => {
  loadingWatchlist.value = true
  try {
    const codes = JSON.parse(localStorage.getItem('watchlist') || '["002459","300750","600519","300827"]')
    const results = await Promise.all(codes.map(c => api.analyze(c).catch(() => null)))
    watchlistStocks.value = results.filter(r => r).map(r => ({ code: r.quote.code, ...r }))
  } finally {
    loadingWatchlist.value = false
  }
}

const loadTopStocks = async () => {
  loadingTop.value = true
  try {
    const result = await api.scan({ limit_up: true }, 10)
    topStocks.value = result.results || []
  } finally {
    loadingTop.value = false
  }
}

onMounted(() => {
  updateTime()
  setInterval(updateTime, 1000)
  loadData()
  loadWatchlist()
  loadTopStocks()
})
</script>

<style scoped>
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 15px;
  margin-bottom: 20px;
}

.stat-card {
  background: var(--bg3);
  border-radius: 12px;
  padding: 20px;
  text-align: center;
  border: 1px solid var(--border);
}

.stat-value {
  font-size: 2em;
  font-weight: bold;
}

.stat-label {
  font-size: 0.85em;
  color: var(--text2);
  margin-top: 5px;
}

.core-card {
  background: linear-gradient(135deg, rgba(0,212,255,0.1), rgba(167,139,250,0.1));
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 20px;
  border: 1px solid rgba(0,212,255,0.2);
}

.core-title {
  font-size: 1.1em;
  font-weight: bold;
  margin-bottom: 15px;
}

.core-items {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 15px;
}

.core-item {
  text-align: center;
}

.core-item .val {
  font-size: 1.5em;
  font-weight: bold;
  color: var(--accent);
}

.core-item .lbl {
  font-size: 0.8em;
  color: var(--text2);
  margin-top: 5px;
}

.indices {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 10px;
}

.index-card {
  background: rgba(0,0,0,0.2);
  border-radius: 10px;
  padding: 12px;
  text-align: center;
}

.index-name {
  font-size: 0.85em;
  color: var(--text2);
}

.index-price {
  font-size: 1.1em;
  font-weight: bold;
  margin: 5px 0;
}

.index-chg {
  font-size: 0.9em;
}

.index-chg.up { color: var(--red); }
.index-chg.down { color: var(--green); }

.quick-actions {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-top: 15px;
}

.quick-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 15px;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s;
  background: rgba(0,0,0,0.2);
}

.quick-btn:hover {
  transform: translateY(-3px);
}

.quick-btn.primary:hover { background: rgba(0,212,255,0.15); }
.quick-btn.danger:hover { background: rgba(248,113,113,0.15); }
.quick-btn.orange:hover { background: rgba(251,146,60,0.15); }
.quick-btn.success:hover { background: rgba(74,222,128,0.15); }

.quick-btn .icon {
  font-size: 1.5em;
  margin-bottom: 8px;
}

.alert-card {
  background: var(--bg3);
  border-radius: 12px;
  padding: 15px;
  margin-bottom: 10px;
  border-left: 4px solid var(--accent);
}

.alert-title {
  font-weight: bold;
}

.alert-meta {
  font-size: 0.85em;
  color: var(--text2);
  margin-top: 5px;
}

.alert-tags {
  margin-top: 8px;
}

.stock-rank {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  font-size: 0.85em;
  background: rgba(255,255,255,0.1);
}

.stock-rank.gold {
  background: linear-gradient(135deg, #f59e0b, #d97706);
  color: #fff;
}

.stock-score {
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 0.85em;
}

.score-high { background: rgba(74,222,128,0.15); color: var(--green); }
.score-mid { background: rgba(0,212,255,0.15); color: var(--accent); }
.score-low { background: rgba(248,113,113,0.15); color: var(--red); }

@media (max-width: 1200px) {
  .core-items { grid-template-columns: repeat(3, 1fr); }
  .indices { grid-template-columns: repeat(3, 1fr); }
}

@media (max-width: 768px) {
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  .core-items { grid-template-columns: repeat(2, 1fr); }
  .indices { grid-template-columns: repeat(2, 1fr); }
  .quick-actions { grid-template-columns: repeat(2, 1fr); }
}
</style>
