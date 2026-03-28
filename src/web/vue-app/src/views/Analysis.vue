<template>
  <div>
    <!-- 搜索框 -->
    <div class="card">
      <div class="search-box">
        <input
          type="text"
          v-model="code"
          placeholder="输入股票代码"
          class="search-input"
          @keyup.enter="analyze"
        >
        <button class="btn btn-primary" @click="analyze" :disabled="loading">
          <span v-if="loading" class="spinner-small"></span>
          <span v-else>🔍 分析</span>
        </button>
      </div>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="card loading-state">
      <div class="spinner"></div>
      <span>分析中，请稍候...</span>
    </div>

    <!-- 股票基本信息 -->
    <template v-else-if="stock">
      <div class="card">
        <div class="stock-header">
          <div class="stock-title">
            <h2>{{ stock.quote?.name }}</h2>
            <span class="stock-code">{{ stock.quote?.code }}</span>
          </div>
          <div class="stock-price">
            <div class="price-main">¥{{ stock.quote?.price?.toFixed(2) }}</div>
            <div class="price-change" :class="stock.quote?.change_pct >= 0 ? 'up' : 'down'">
              {{ stock.quote?.change_pct >= 0 ? '+' : '' }}{{ stock.quote?.change_pct?.toFixed(2) }}%
            </div>
          </div>
        </div>
      </div>

      <!-- 周期切换 -->
      <div class="card period-card">
        <div class="period-selector">
          <button
            v-for="p in periods"
            :key="p.value"
            class="period-btn"
            :class="{ active: period === p.value }"
            @click="changePeriod(p.value)"
          >{{ p.label }}</button>
        </div>
        <div class="chart-legend">
          <span class="legend-item"><span class="dot" style="background:#ff9800"></span>MA5</span>
          <span class="legend-item"><span class="dot" style="background:#2196f3"></span>MA10</span>
          <span class="legend-item"><span class="dot" style="background:#9c27b0"></span>MA20</span>
          <span class="legend-item"><span class="dot" style="background:#4caf50"></span>MA60</span>
          <span class="legend-item"><span class="dot" style="background:#2196f3"></span>K线</span>
          <span class="legend-item"><span class="dot" style="background:#ff9800"></span>KDJ</span>
          <span class="legend-item"><span class="dot-bar red"></span>DIF红柱</span>
          <span class="legend-item"><span class="dot-bar green"></span>MACD绿柱</span>
        </div>
      </div>

      <!-- 合并图表 -->
      <div class="card">
        <div class="chart-area-label kline-label">📈 K线走势</div>
        <div ref="klineRef" class="chart-panel kline-panel"></div>
        
        <div class="chart-area-label kdj-label">📊 KDJ指标 <span class="sub-hint">K线/D线/J线(虚线)</span></div>
        <div ref="kdjRef" class="chart-panel kdj-panel"></div>
        
        <div class="chart-area-label macd-label">📉 MACD指标 <span class="sub-hint">DIF/DEA/MACD柱</span></div>
        <div ref="macdRef" class="chart-panel macd-panel"></div>
      </div>

      <!-- 指标汇总 -->
      <div class="card">
        <div class="card-title">🎯 指标汇总</div>
        <div class="indicators-grid">
          <div class="indicator-section">
            <h4>均线系统</h4>
            <div class="indicator-tags">
              <span class="tag" :class="stock.indicators?.above_ma5 ? 'tag-green' : 'tag-red'">
                MA5 {{ stock.indicators?.ma5?.toFixed(2) }}
              </span>
              <span class="tag" :class="stock.indicators?.above_ma10 ? 'tag-green' : 'tag-red'">
                MA10 {{ stock.indicators?.ma10?.toFixed(2) }}
              </span>
              <span class="tag" :class="stock.indicators?.above_ma20 ? 'tag-green' : 'tag-red'">
                MA20 {{ stock.indicators?.ma20?.toFixed(2) }}
              </span>
              <span class="tag" :class="stock.indicators?.above_ma60 ? 'tag-green' : 'tag-red'">
                MA60 {{ stock.indicators?.ma60?.toFixed(2) }}
              </span>
            </div>
          </div>
          <div class="indicator-section">
            <h4>信号强度</h4>
            <div class="indicator-tags">
              <span v-if="stock.indicators?.['双金信号']" class="tag tag-gold">✨双金信号</span>
              <span v-if="stock.indicators?.['双死信号']" class="tag tag-red">💀双死信号</span>
              <span v-if="stock.indicators?.['多头排列']" class="tag tag-green">✅多头排列</span>
              <span v-if="stock.indicators?.['空头排列']" class="tag tag-red">❌空头排列</span>
              <span v-if="stock.indicators?.['强势N字']" class="tag tag-orange">🔥强势N字</span>
              <span v-if="stock.indicators?.['一阳穿三线']" class="tag tag-orange">⚔️一阳穿三线</span>
              <span class="tag tag-blue">📊评分: {{ Math.round(stock.indicators?.signal_score || 0) }}</span>
            </div>
          </div>
        </div>

        <!-- KDJ/MACD数值 -->
        <div class="index-brief">
          <div class="brief-group">
            <div class="brief-title">KDJ</div>
            <div class="brief-row">
              <span class="k-label">K</span><span class="k-val k-color">{{ stock.indicators?.kdj_k?.toFixed(2) }}</span>
              <span class="k-label">D</span><span class="k-val d-color">{{ stock.indicators?.kdj_d?.toFixed(2) }}</span>
              <span class="k-label">J</span><span class="k-val j-color">{{ stock.indicators?.kdj_j?.toFixed(2) }}</span>
              <span class="brief-status" :class="kdjStatusClass">{{ kdjStatus }}</span>
            </div>
          </div>
          <div class="brief-group">
            <div class="brief-title">MACD</div>
            <div class="brief-row">
              <span class="k-label">DIF</span><span class="k-val" :class="dif >= 0 ? 'up' : 'down'">{{ stock.indicators?.macd_dif?.toFixed(4) }}</span>
              <span class="k-label">DEA</span><span class="k-val d-color">{{ stock.indicators?.macd_dea?.toFixed(4) }}</span>
              <span class="k-label">柱</span><span class="k-val" :class="macdBarClass">{{ macdBar }}</span>
              <span class="brief-status" :class="stock.indicators?.macd_above_zero ? 'up' : 'down'">
                {{ stock.indicators?.macd_above_zero ? '零轴上方' : '零轴下方' }}
              </span>
            </div>
          </div>
          <div class="volume-brief">
            <span class="vol-label">量比</span>
            <span class="vol-val" :class="stock.indicators?.volume_ratio >= 1.5 ? 'orange' : ''">
              {{ stock.indicators?.volume_ratio?.toFixed(2) }}
            </span>
            <span v-if="stock.indicators?.volume_ratio >= 2" class="tag tag-orange" style="margin-left:8px">🔥巨量</span>
            <span v-else-if="stock.indicators?.volume_ratio >= 1.5" class="tag tag-orange" style="margin-left:8px">📈放量</span>
            <span v-else-if="stock.indicators?.volume_ratio < 0.5" class="tag tag-gray" style="margin-left:8px">📉缩量</span>
          </div>
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="card action-buttons">
        <button class="btn btn-primary" @click="addToWatchlist">⭐ 添加到自选股</button>
        <button class="btn btn-secondary" @click="resetAnalysis">🔍 分析其他股票</button>
      </div>
    </template>

    <!-- 空状态 -->
    <div v-else class="card empty-state">
      <div class="empty-icon">📈</div>
      <p>输入股票代码进行技术分析</p>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, nextTick, computed, onBeforeUnmount } from 'vue'
import { api } from '../api'
import * as echarts from 'echarts'

const props = defineProps({ initialCode: String })
const code = ref(props.initialCode || '')
const stock = ref(null)
const loading = ref(false)
const klines = ref([])
const klineRef = ref(null)
const kdjRef = ref(null)
const macdRef = ref(null)
const period = ref(60)
let klineChart = null
let kdjChart = null
let macdChart = null
let rendered = false

const periods = [
  { label: '日K', value: 60 },
  { label: '周K', value: 120 },
  { label: '月K', value: 250 }
]

const dif = computed(() => stock.value?.indicators?.macd_dif || 0)

const kdjStatus = computed(() => {
  const k = stock.value?.indicators?.kdj_k
  if (!k) return '--'
  if (k < 20) return '超卖'
  if (k > 80) return '超买'
  if (stock.value.indicators?.kdj_cross_up) return '金叉'
  if (stock.value.indicators?.kdj_cross_down) return '死叉'
  return '中性'
})

const kdjStatusClass = computed(() => {
  const k = stock.value?.indicators?.kdj_k
  if (!k) return ''
  if (k < 20 || stock.value.indicators?.kdj_cross_up) return 'up'
  if (k > 80 || stock.value.indicators?.kdj_cross_down) return 'down'
  return ''
})

const macdBar = computed(() => {
  const d = stock.value?.indicators?.macd_dif || 0
  const dea = stock.value?.indicators?.macd_dea || 0
  return ((d - dea) * 2).toFixed(4)
})

const macdBarClass = computed(() => {
  const d = stock.value?.indicators?.macd_dif || 0
  const dea = stock.value?.indicators?.macd_dea || 0
  return d >= dea ? 'up' : 'down'
})

const changePeriod = (p) => {
  period.value = p
  renderAllCharts()
}

const resetAnalysis = () => {
  code.value = ''
  stock.value = null
  klines.value = []
  destroyCharts()
}

const destroyCharts = () => {
  if (klineChart) { klineChart.dispose(); klineChart = null }
  if (kdjChart) { kdjChart.dispose(); kdjChart = null }
  if (macdChart) { macdChart.dispose(); macdChart = null }
  rendered = false
}

const analyze = async () => {
  if (!code.value.trim()) return
  loading.value = true
  destroyCharts()
  klines.value = []
  try {
    const [klRes, anaRes] = await Promise.all([
      fetch('/api/klines/' + code.value.trim() + '?days=250').then(r => r.json()),
      api.analyze(code.value.trim())
    ])
    klines.value = klRes.klines || []
    stock.value = anaRes
    await nextTick()
    setTimeout(() => { renderAllCharts() }, 50)
  } catch (e) {
    console.error('分析失败:', e)
    alert('分析失败，请检查股票代码')
  } finally {
    loading.value = false
  }
}

// ===== 计算函数 =====
const calcAllMA = (closes, n) => {
  return closes.map((_, i) => {
    if (i < n - 1) return '-'
    const sum = closes.slice(i - n + 1, i + 1).reduce((a, b) => a + b, 0)
    return +(sum / n).toFixed(2)
  })
}

const calcKDJ = (klines) => {
  const n = 9
  const closes = klines.map(k => k.close)
  const highs = klines.map(k => k.high)
  const lows = klines.map(k => k.low)
  const kK = [], kD = [], kJ = []
  let kVal = 50, dVal = 50
  for (let i = 0; i < closes.length; i++) {
    if (i < n - 1) { kK.push('-'); kD.push('-'); kJ.push('-'); continue }
    const hs = highs.slice(i - n + 1, i + 1)
    const ls = lows.slice(i - n + 1, i + 1)
    const hN = Math.max(...hs), lN = Math.min(...ls)
    const rsv = hN === lN ? 50 : (closes[i] - lN) / (hN - lN) * 100
    kVal = kVal * 2 / 3 + rsv * 1 / 3
    dVal = dVal * 2 / 3 + kVal * 1 / 3
    kK.push(+kVal.toFixed(2))
    kD.push(+dVal.toFixed(2))
    kJ.push(+(3 * kVal - 2 * dVal).toFixed(2))
  }
  return { kK, kD, kJ }
}

const calcMACD = (klines) => {
  const closes = klines.map(k => k.close)
  const ema = (arr, n) => {
    const k = 2 / (n + 1)
    let r = [arr[0]]
    for (let i = 1; i < arr.length; i++) r.push(arr[i] * k + r[i - 1] * (1 - k))
    return r
  }
  const e12 = ema(closes, 12)
  const e26 = ema(closes, 26)
  const dif = e12.map((v, i) => +(v - e26[i]).toFixed(4))
  const dea = ema(dif, 9)
  const macd = dif.map((v, i) => +((v - dea[i]) * 2).toFixed(4))
  return {
    dif: dif.map(v => isNaN(v) ? '-' : v),
    dea: dea.map(v => isNaN(v) ? '-' : v),
    macd: macd.map(v => isNaN(v) ? '-' : v)
  }
}

// ===== 渲染所有图表 =====
const renderAllCharts = () => {
  if (!klines.value.length) return
  if (!klineRef.value || !kdjRef.value || !macdRef.value) return

  const data = klines.value.slice(-period.value)
  const dates = data.map(k => k.date)
  const closes = data.map(k => k.close)
  const ma5 = calcAllMA(closes, 5)
  const ma10 = calcAllMA(closes, 10)
  const ma20 = calcAllMA(closes, 20)
  const ma60 = calcAllMA(closes, 60)
  const { kK, kD, kJ } = calcKDJ(data)
  const { dif, dea, macd } = calcMACD(data)

  // === K线图 ===
  if (klineChart) klineChart.dispose()
  klineChart = echarts.init(klineRef.value)

  const baseOption = {
    backgroundColor: 'transparent',
    animation: false,
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross', crossStyle: { color: '#888' } },
      formatter: function(params) {
        const valid = params.filter(p => p.value !== '-' && p.value !== undefined && p.value !== null && p.value !== '')
        if (!valid.length) return ''
        let html = valid[0].axisValue + '<br/>'
        valid.forEach(p => {
          let v = typeof p.value === 'number' ? (p.seriesName === 'K线' ?
            '开:' + p.value[1].toFixed(2) + ' 收:' + p.value[2].toFixed(2) + ' 高:' + p.value[3].toFixed(2) + ' 低:' + p.value[0].toFixed(2) :
            p.value.toFixed(2)) : p.value
          html += p.marker + ' ' + p.seriesName + ': ' + v + '<br/>'
        })
        return html
      }
    },
    grid: { left: '8%', right: '6%', top: '8%', bottom: '8%' },
    xAxis: {
      type: 'category', data: dates,
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#888', fontSize: 9 }
    },
    yAxis: {
      scale: true,
      splitLine: { lineStyle: { color: '#333' } },
      axisLabel: {
        color: '#888',
        fontSize: 10,
        formatter: function(v) { return v.toFixed(0) }
      }
    },
    dataZoom: [
      { type: 'inside', start: 0, end: 100 },
      { type: 'slider', bottom: 2, height: 18, borderColor: '#444', fillerColor: 'rgba(0,212,255,0.1)', handleStyle: { color: '#00d4ff' }, textStyle: { color: '#888', fontSize: 9 }, start: 0, end: 100 }
    ]
  }

  klineChart.setOption({
    ...baseOption,
    series: [
      {
        name: 'K线', type: 'candlestick',
        data: data.map(k => [k.open, k.close, k.low, k.high]),
        itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' }
      },
      { name: 'MA5', type: 'line', data: ma5, smooth: true, lineStyle: { width: 1, color: '#ff9800' }, symbol: 'none' },
      { name: 'MA10', type: 'line', data: ma10, smooth: true, lineStyle: { width: 1, color: '#2196f3' }, symbol: 'none' },
      { name: 'MA20', type: 'line', data: ma20, smooth: true, lineStyle: { width: 1, color: '#9c27b0' }, symbol: 'none' },
      { name: 'MA60', type: 'line', data: ma60, smooth: true, lineStyle: { width: 1.5, color: '#4caf50' }, symbol: 'none' }
    ]
  })

  // === KDJ图 ===
  if (kdjChart) kdjChart.dispose()
  kdjChart = echarts.init(kdjRef.value)

  kdjChart.setOption({
    ...baseOption,
    series: [
      { name: 'K', type: 'line', data: kK, smooth: true, lineStyle: { width: 1.5, color: '#2196f3' }, symbol: 'none' },
      { name: 'D', type: 'line', data: kD, smooth: true, lineStyle: { width: 1.5, color: '#9c27b0' }, symbol: 'none' },
      { name: 'J', type: 'line', data: kJ, smooth: true, lineStyle: { width: 1, color: '#ff9800', type: 'dashed' }, symbol: 'none' }
    ]
  })

  // === MACD图 ===
  if (macdChart) macdChart.dispose()
  macdChart = echarts.init(macdRef.value)

  macdChart.setOption({
    ...baseOption,
    series: [
      { name: 'DIF', type: 'line', data: dif, smooth: true, lineStyle: { width: 1.5, color: '#2196f3' }, symbol: 'none' },
      { name: 'DEA', type: 'line', data: dea, smooth: true, lineStyle: { width: 1.5, color: '#9c27b0' }, symbol: 'none' },
      {
        name: 'MACD', type: 'bar', data: macd,
        barWidth: '65%',
        itemStyle: {
          color: function(params) {
            const v = typeof params.value === 'number' ? params.value : 0
            return v >= 0 ? '#ef5350' : '#26a69a'
          }
        }
      }
    ]
  })

  window.addEventListener('resize', handleResize)
  rendered = true
}

const handleResize = () => {
  klineChart && klineChart.resize()
  kdjChart && kdjChart.resize()
  macdChart && macdChart.resize()
}

const addToWatchlist = () => {
  if (!stock.value) return
  const wl = JSON.parse(localStorage.getItem('watchlist') || '[]')
  const c = stock.value.quote?.code
  if (!wl.includes(c)) {
    wl.push(c)
    localStorage.setItem('watchlist', JSON.stringify(wl))
    alert('已添加到自选股')
  } else {
    alert('已在自选股中')
  }
}

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  destroyCharts()
})

watch(() => props.initialCode, (v) => { if (v) { code.value = v; analyze() } }, { immediate: true })
</script>

<style scoped>
.search-box { display: flex; gap: 10px; }
.search-input {
  flex: 1; padding: 12px 16px;
  background: rgba(0,0,0,0.2); border: 1px solid var(--border);
  border-radius: 10px; color: var(--text); font-size: 1em;
}
.search-input:focus { outline: none; border-color: var(--accent); }

.loading-state {
  display: flex; flex-direction: column; align-items: center;
  justify-content: center; padding: 60px; color: var(--text2);
}

.stock-header { display: flex; justify-content: space-between; align-items: center; }
.stock-title h2 { margin: 0; font-size: 1.5em; }
.stock-code { color: var(--text2); font-size: 0.9em; }
.stock-price { text-align: right; }
.price-main { font-size: 2em; font-weight: bold; }
.price-change { font-size: 1.2em; }
.price-change.up { color: var(--red); }
.price-change.down { color: var(--green); }

.period-card {
  display: flex; align-items: center; gap: 20px;
  padding: 12px 20px; flex-wrap: wrap;
}
.period-selector { display: flex; gap: 8px; }
.period-btn {
  padding: 6px 16px;
  background: rgba(0,0,0,0.2); border: 1px solid var(--border);
  border-radius: 8px; color: var(--text2); cursor: pointer;
  font-size: 0.9em; transition: all 0.2s;
}
.period-btn.active {
  background: rgba(0,212,255,0.15); border-color: var(--accent); color: var(--accent);
}

.chart-legend {
  display: flex; flex-wrap: wrap; gap: 12px;
  font-size: 0.8em; color: var(--text2);
  margin-left: auto;
}
.legend-item {
  display: flex; align-items: center; gap: 4px;
}
.dot {
  width: 10px; height: 3px; border-radius: 2px; display: inline-block;
}
.dot-bar {
  width: 8px; height: 8px; border-radius: 2px; display: inline-block;
}
.dot-bar.red { background: #ef5350; }
.dot-bar.green { background: #26a69a; }

.chart-area-label {
  padding: 8px 12px;
  font-size: 0.9em; font-weight: bold;
  color: var(--accent);
  border-left: 3px solid var(--accent);
  background: rgba(0,212,255,0.05);
  border-radius: 4px 4px 0 0;
}
.sub-hint {
  font-size: 0.8em; font-weight: normal; color: var(--text2); margin-left: 8px;
}

.chart-panel { width: 100%; height: 200px; background: rgba(0,0,0,0.2); border-radius: 0 0 8px 8px; }
.kline-panel { height: 280px; }

.indicators-grid { display: flex; flex-direction: column; gap: 15px; margin-top: 12px; }
.indicator-section h4 { color: var(--text2); margin-bottom: 8px; font-size: 0.9em; }
.indicator-tags { display: flex; flex-wrap: wrap; gap: 8px; }

.index-brief {
  margin-top: 15px; padding-top: 15px;
  border-top: 1px solid var(--border);
  display: flex; flex-direction: column; gap: 10px;
}
.brief-group { display: flex; align-items: center; gap: 12px; }
.brief-title {
  font-size: 0.8em; color: var(--text2); font-weight: bold; min-width: 36px;
}
.brief-row { display: flex; align-items: center; gap: 10px; flex: 1; }
.k-label { font-size: 0.75em; color: var(--text2); min-width: 20px; }
.k-val { font-size: 1em; font-weight: bold; }
.k-color { color: #2196f3; }
.d-color { color: #9c27b0; }
.j-color { color: #ff9800; }
.brief-status { font-size: 0.85em; padding: 2px 8px; border-radius: 4px; }
.brief-status.up { background: rgba(74,222,128,0.15); color: var(--green); }
.brief-status.down { background: rgba(248,113,113,0.15); color: var(--red); }

.volume-brief { display: flex; align-items: center; gap: 8px; }
.vol-label { font-size: 0.8em; color: var(--text2); }
.vol-val { font-size: 1.5em; font-weight: bold; }
.vol-val.orange { color: var(--orange); }
.up { color: var(--red); }
.down { color: var(--green); }

.action-buttons { display: flex; gap: 10px; }
.empty-state {
  display: flex; flex-direction: column; align-items: center;
  justify-content: center; padding: 60px; color: var(--text2);
}
.empty-icon { font-size: 3em; margin-bottom: 10px; }

.spinner-small {
  width: 14px; height: 14px;
  border: 2px solid var(--border); border-top-color: var(--accent);
  border-radius: 50%; animation: spin 1s linear infinite; display: inline-block;
}
@keyframes spin { to { transform: rotate(360deg); } }
</style>
