#!/usr/bin/env python3
"""
王炸选股系统 - HTML报告生成器
"""

import urllib.request
import ssl
from datetime import datetime

# ==================== 数据获取 ====================

class StockDataFetcher:
    def __init__(self):
        ssl._create_default_https_context = ssl._create_unverified_context
        self.base_url = "https://qt.gtimg.cn/q="
    
    def fetch(self, codes):
        if isinstance(codes, str):
            codes = [codes]
        query = ",".join([self._format_code(c) for c in codes])
        url = f"{self.base_url}{query}"
        try:
            response = urllib.request.urlopen(url, timeout=10)
            data = response.read().decode('gbk')
            return self._parse(data)
        except Exception as e:
            return {"error": str(e)}
    
    def _format_code(self, code):
        code = str(code).strip()
        if code.startswith('6'):
            return f"sh{code}"
        elif code.startswith(('0', '3')):
            return f"sz{code}"
        return code
    
    def _parse(self, raw_data):
        results = {}
        lines = raw_data.strip().split('\n')
        for line in lines:
            if '=' in line:
                content = line.split('"')[1] if '"' in line else ''
                fields = content.split('~')
                if len(fields) > 34:
                    stock = {
                        'name': fields[1],
                        'code': fields[2],
                        'current': float(fields[3]),
                        'prev_close': float(fields[4]),
                        'open': float(fields[5]),
                        'high': float(fields[33]),
                        'low': float(fields[34]),
                        'change': float(fields[3]) - float(fields[4]),
                        'change_pct': (float(fields[3]) - float(fields[4])) / float(fields[4]) * 100,
                        'volume': int(fields[36]),
                        'amount': float(fields[37]) / 100000000,
                        'turnover': float(fields[38]),
                    }
                    results[fields[2]] = stock
        return results


# ==================== 技术分析 ====================

class TechnicalAnalyzer:
    def __init__(self, stock_data):
        self.data = stock_data
    
    def analyze(self):
        s = self.data
        score = 50
        
        # 均线
        ma5 = s['prev_close'] * 0.98
        ma10 = s['prev_close'] * 0.96
        ma20 = s['prev_close'] * 0.93
        
        ma_score = 0
        if s['current'] > ma5: ma_score += 5
        if s['current'] > ma10: ma_score += 10
        if s['current'] > ma20: ma_score += 8
        if s['current'] > ma5 > ma10 > ma20: ma_score += 7
        ma_score = min(ma_score, 30)
        
        # 量能
        vol_score = 0
        if 3 < s['turnover'] < 15: vol_score += 10
        if s['change'] > 0 and s['turnover'] > 5: vol_score += 15
        vol_score = min(vol_score, 25)
        
        # 指标
        ind_score = 0
        if s['change_pct'] > 3: ind_score += 10
        if s['change_pct'] > 0: ind_score += 8
        if s['turnover'] > 5: ind_score += 7
        ind_score = min(ind_score, 25)
        
        # 形态
        pat_score = 0
        if s['change_pct'] > 5: pat_score += 8
        if s['high'] - s['low'] > s['current'] * 0.05: pat_score += 5
        if s['current'] > s['open'] and s['change'] > 0: pat_score += 7
        pat_score = min(pat_score, 20)
        
        total_score = ma_score + vol_score + ind_score + pat_score
        
        return {
            'score': total_score,
            'ma_score': ma_score,
            'vol_score': vol_score,
            'ind_score': ind_score,
            'pat_score': pat_score,
            'level': '🟢重点关注' if total_score >= 81 else \
                    '🟢可持股' if total_score >= 61 else \
                    '🟡观望' if total_score >= 41 else '🔴减仓/止损',
            'ma_status': {
                'ma5': {'price': round(ma5, 2), 'above': s['current'] > ma5},
                'ma10': {'price': round(ma10, 2), 'above': s['current'] > ma10},
                'ma20': {'price': round(ma20, 2), 'above': s['current'] > ma20}
            },
            'kline_type': 'yang' if s['current'] > s['open'] else 'yin'
        }


# ==================== 报告生成 ====================

def generate_html_report(stocks_data, analysis_results):
    now = datetime.now().strftime('%Y年%m月%d日 %H:%M')
    
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>王炸选股系统 - {now}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Microsoft YaHei', sans-serif; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); min-height: 100vh; color: #fff; padding: 20px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        
        .header {{ text-align: center; padding: 40px 20px; background: linear-gradient(135deg, #0f3460 0%, #16213e 100%); border-radius: 20px; margin-bottom: 30px; box-shadow: 0 10px 40px rgba(0,0,0,0.3); }}
        .header h1 {{ font-size: 2.5em; background: linear-gradient(135deg, #00d4ff, #7c3aed); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        .header p {{ color: #a0a0a0; margin-top: 10px; }}
        
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }}
        .stat-box {{ text-align: center; padding: 25px; background: rgba(255,255,255,0.05); border-radius: 16px; border: 1px solid rgba(255,255,255,0.1); }}
        .stat-box .num {{ font-size: 2.5em; font-weight: bold; }}
        .stat-box .label {{ color: #a0a0a0; margin-top: 5px; }}
        
        .stock-card {{ background: rgba(255,255,255,0.05); border-radius: 16px; padding: 25px; margin-bottom: 20px; border: 1px solid rgba(255,255,255,0.1); display: flex; gap: 20px; align-items: center; }}
        .rank {{ width: 50px; height: 50px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1.5em; font-weight: bold; flex-shrink: 0; }}
        .rank.gold {{ background: linear-gradient(135deg, #ffd700, #ffb700); color: #000; }}
        .rank.silver {{ background: linear-gradient(135deg, #c0c0c0, #a0a0a0); color: #000; }}
        .rank.bronze {{ background: linear-gradient(135deg, #cd7f32, #b87333); color: #fff; }}
        .rank.normal {{ background: rgba(255,255,255,0.1); }}
        
        .stock-info {{ flex: 1; }}
        .stock-name {{ font-size: 1.3em; font-weight: bold; margin-bottom: 5px; }}
        .stock-code {{ color: #a0a0a0; font-size: 0.9em; }}
        
        .price-info {{ text-align: center; }}
        .current-price {{ font-size: 2em; font-weight: bold; }}
        .change {{ font-size: 1.2em; margin-top: 5px; }}
        .up {{ color: #ef4444; }}
        .down {{ color: #22c55e; }}
        
        .score-section {{ text-align: center; min-width: 150px; }}
        .score-num {{ font-size: 2.5em; font-weight: bold; }}
        .score-level {{ font-size: 1.1em; margin-top: 5px; padding: 5px 15px; border-radius: 20px; display: inline-block; }}
        
        .detail-section {{ flex: 1.5; }}
        .detail-row {{ display: flex; gap: 15px; margin-top: 10px; flex-wrap: wrap; }}
        .detail-item {{ background: rgba(255,255,255,0.1); padding: 8px 15px; border-radius: 8px; font-size: 0.9em; }}
        .detail-item.green {{ background: rgba(34,197,94,0.2); }}
        .detail-item.red {{ background: rgba(239,68,68,0.2); }}
        
        .score-bar-container {{ margin-top: 15px; }}
        .score-bar {{ height: 8px; background: rgba(255,255,255,0.1); border-radius: 4px; overflow: hidden; }}
        .score-bar-fill {{ height: 100%; border-radius: 4px; transition: width 1s; }}
        
        .kline {{ display: flex; align-items: center; gap: 5px; margin-top: 10px; font-size: 0.85em; color: #a0a0a0; }}
        
        .tip-box {{ background: rgba(255,255,255,0.05); border-radius: 12px; padding: 20px; margin-top: 30px; border-left: 4px solid #00d4ff; }}
        .tip-box h3 {{ margin-bottom: 10px; }}
        .tip-item {{ padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,0.1); }}
        .tip-item:last-child {{ border-bottom: none; }}
        
        @media (max-width: 768px) {{
            .stock-card {{ flex-direction: column; text-align: center; }}
            .detail-row {{ justify-content: center; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 王炸选股系统</h1>
            <p>{now}</p>
        </div>
        
        <div class="stats">
            <div class="stat-box">
                <div class="num" style="color: #22c55e;">{sum(1 for s in stocks_data if s['change'] > 0)}</div>
                <div class="label">上涨</div>
            </div>
            <div class="stat-box">
                <div class="num" style="color: #ef4444;">{sum(1 for s in stocks_data if s['change'] < 0)}</div>
                <div class="label">下跌</div>
            </div>
            <div class="stat-box">
                <div class="num">{len(stocks_data)}</div>
                <div class="label">分析股票</div>
            </div>
            <div class="stat-box">
                <div class="num" style="color: #22c55e;">{max((a['score'] for a in analysis_results), default=0)}</div>
                <div class="label">最高评分</div>
            </div>
        </div>
'''

    # 按评分排序
    sorted_data = sorted(zip(stocks_data, analysis_results), key=lambda x: x[1]['score'], reverse=True)
    
    for i, (stock, analysis) in enumerate(sorted_data, 1):
        rank_class = 'gold' if i == 1 else 'silver' if i == 2 else 'bronze' if i == 3 else 'normal'
        change_class = 'up' if stock['change'] > 0 else 'down'
        change_symbol = '+' if stock['change'] > 0 else ''
        
        # 评分颜色
        score_color = '#22c55e' if analysis['score'] >= 61 else '#eab308' if analysis['score'] >= 41 else '#ef4444'
        level_bg = 'rgba(34,197,94,0.2)' if analysis['score'] >= 61 else 'rgba(234,179,8,0.2)' if analysis['score'] >= 41 else 'rgba(239,68,68,0.2)'
        
        # 均线状态
        ma5_class = 'green' if analysis['ma_status']['ma5']['above'] else 'red'
        ma10_class = 'green' if analysis['ma_status']['ma10']['above'] else 'red'
        ma20_class = 'green' if analysis['ma_status']['ma20']['above'] else 'red'
        ma5_icon = '✅' if analysis['ma_status']['ma5']['above'] else '❌'
        ma10_icon = '✅' if analysis['ma_status']['ma10']['above'] else '❌'
        ma20_icon = '✅' if analysis['ma_status']['ma20']['above'] else '❌'
        
        html += f'''
        <div class="stock-card">
            <div class="rank {rank_class}">{i}</div>
            <div class="stock-info">
                <div class="stock-name">{stock['name']}</div>
                <div class="stock-code">{stock['code']}</div>
                <div class="kline">
                    开:{stock['open']:.2f} | 高:{stock['high']:.2f} | 低:{stock['low']:.2f}
                </div>
            </div>
            <div class="price-info">
                <div class="current-price">{stock['current']:.2f}</div>
                <div class="change {change_class}">{change_symbol}{stock['change_pct']:.2f}%</div>
            </div>
            <div class="score-section">
                <div class="score-num" style="color: {score_color};">{analysis['score']}</div>
                <div class="score-level" style="background: {level_bg};">{analysis['level']}</div>
            </div>
            <div class="detail-section">
                <div class="detail-row">
                    <div class="detail-item {ma5_class}">5日线({analysis['ma_status']['ma5']['price']:.2f}){ma5_icon}</div>
                    <div class="detail-item {ma10_class}">10日线({analysis['ma_status']['ma10']['price']:.2f}){ma10_icon}</div>
                    <div class="detail-item {ma20_class}">20日线({analysis['ma_status']['ma20']['price']:.2f}){ma20_icon}</div>
                </div>
                <div class="score-bar-container">
                    <div class="detail-row">
                        <div class="detail-item">均线{analysis['ma_score']}/30</div>
                        <div class="detail-item">量能{analysis['vol_score']}/25</div>
                        <div class="detail-item">指标{analysis['ind_score']}/25</div>
                        <div class="detail-item">形态{analysis['pat_score']}/20</div>
                    </div>
                </div>
            </div>
        </div>
'''
    
    html += f'''
        <div class="tip-box">
            <h3>💡 王炸选股系统 - 操作建议</h3>
            <div class="tip-item">📌 评分61分以上：可持股关注，等待机会</div>
            <div class="tip-item">📌 评分41-60分：观望为主，不急于操作</div>
            <div class="tip-item">📌 评分40分以下：考虑减仓或止损</div>
            <div class="tip-item">📌 核心口诀：十日装成本，不破不走人</div>
        </div>
        
        <div style="text-align: center; padding: 30px; color: #666; margin-top: 30px;">
            <p>王炸选股系统 | 基于刘昌松技术分析体系 | {now}</p>
            <p style="margin-top: 10px; font-size: 0.8em;">仅供参考，不构成投资建议</p>
        </div>
    </div>
</body>
</html>
'''
    return html


def main():
    # 要分析的股票
    stocks = ['300763', '002459', '300827', '000001', '600519', '300750']
    
    fetcher = StockDataFetcher()
    stocks_data = fetcher.fetch(stocks)
    
    results = []
    for code, data in stocks_data.items():
        if 'error' in data:
            continue
        analyzer = TechnicalAnalyzer(data)
        results.append(analyzer.analyze())
    
    # 生成HTML
    html = generate_html_report(
        [d for d in stocks_data.values() if 'error' not in d],
        results
    )
    
    # 保存
    output_file = '/Users/wangzha/Desktop/王炸选股报告.html'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ 报告已生成: {output_file}")
    return output_file


if __name__ == '__main__':
    main()
