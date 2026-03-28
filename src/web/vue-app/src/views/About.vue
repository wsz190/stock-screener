<template>
  <div>
    <div class="card">
      <div class="card-title" style="font-size:1.3em;margin-bottom:15px">ℹ️ 关于王炸智能选股系统</div>
      <p style="color:var(--text2);margin-bottom:15px">智能选股工具，帮助投资者更科学地进行股票筛选和决策。</p>

      <div class="stats-grid" style="margin-top:20px">
        <div class="stat-card">
          <div class="stat-value">📡</div>
          <div class="stat-label">实时数据</div>
          <div style="font-size:0.8em;color:var(--text3);margin-top:5px">腾讯/新浪财经</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">📊</div>
          <div class="stat-label">技术指标</div>
          <div style="font-size:0.8em;color:var(--text3);margin-top:5px">KDJ/MACD/均线</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">🎯</div>
          <div class="stat-label">双金信号</div>
          <div style="font-size:0.8em;color:var(--text3);margin-top:5px">KDJ+MACD共振</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">⚡</div>
          <div class="stat-label">快速扫描</div>
          <div style="font-size:0.8em;color:var(--text3);margin-top:5px">全A股筛选</div>
        </div>
      </div>

      <div class="disclaimer">
        ⚠️ <strong>风险提示</strong><br>
        本系统仅供参考，不构成任何投资建议。股票投资有风险，决策需谨慎。过去的收益不代表未来表现。
      </div>
    </div>

    <div class="card">
      <div class="card-title" style="margin-bottom:15px">📋 版本信息</div>
      <div style="color:var(--text2);line-height:1.8">
        <div>版本: <strong>v1.0.0</strong></div>
        <div>前端: Vue 3 + Vite</div>
        <div>后端: Python + FastAPI</div>
        <div>数据源: 腾讯财经、新浪财经</div>
      </div>
    </div>

    <div class="card">
      <div class="card-title" style="margin-bottom:15px">🚀 功能特性</div>
      <ul style="color:var(--text2);line-height:2;list-style:none">
        <li>✅ 双金信号检测（KDJ+MACD金叉共振）</li>
        <li>✅ 双死信号检测（KDJ+MACD死叉共振）</li>
        <li>✅ 均线系统分析（MA5/10/20/60/120/250）</li>
        <li>✅ 多头/空头排列检测</li>
        <li>✅ 一阳穿三线形态识别</li>
        <li>✅ N字结构/强势N字检测</li>
        <li>✅ 周日共振信号</li>
        <li>✅ 量比分析（放量/缩量）</li>
        <li>✅ 实时异动监控</li>
        <li>✅ 自选股管理</li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
.disclaimer {
  margin-top: 20px;
  padding: 15px;
  background: rgba(248, 113, 113, 0.1);
  border-radius: 8px;
  border-left: 4px solid var(--red);
  font-size: 0.9em;
  color: var(--text2);
}
</style>
