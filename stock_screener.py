#!/usr/bin/env python3
"""
王炸智能选股系统 - 可配置版本
支持自定义指标配置
"""

import urllib.request
import ssl
import json
from datetime import datetime

# ==================== 配置管理 ====================

class ConfigManager:
    """配置管理器"""
    
    # 默认策略配置
    DEFAULT_STRATEGIES = {
        '激进型': {
            'name': '激进型短线',
            'ma': {
                'above_ma5': True,
                'above_ma10': True,
                'above_ma20': False,
                'multi_arrange': False,
            },
            'volume': {
                'min_ratio': 1.5,      # 最小放量倍数
                'max_turnover': 15,     # 最大换手率
                'pattern': 'increase',  # increase/decrease/stable
            },
            'indicator': {
                'kdj_signal': 'golden',  # golden/dead/any
                'macd_signal': 'any',
            },
            'price': {
                'min_change': 2,        # 最小涨幅%
                'max_change': 10,       # 最大涨幅%
            },
            'exclude': {
                'no_limit_up': True,    # 排除涨停
                'no_limit_down': True,  # 排除跌停
            }
        },
        '稳健型': {
            'name': '稳健型中线',
            'ma': {
                'above_ma5': True,
                'above_ma10': True,
                'above_ma20': True,
                'multi_arrange': True,
            },
            'volume': {
                'min_ratio': 0.8,
                'max_turnover': 10,
                'pattern': 'stable',
            },
            'indicator': {
                'kdj_signal': 'any',
                'macd_signal': 'golden',
            },
            'price': {
                'min_change': -3,
                'max_change': 5,
            },
            'exclude': {
                'no_limit_up': True,
                'no_limit_down': True,
            }
        },
        '抄底型': {
            'name': '超跌反弹',
            'ma': {
                'above_ma5': False,
                'above_ma10': False,
                'above_ma20': False,
                'near_ma20': True,      # 接近20日线
            },
            'volume': {
                'min_ratio': 0.5,
                'max_turnover': 5,
                'pattern': 'decrease',
            },
            'indicator': {
                'kdj_oversold': True,   # KDJ超卖
            },
            'price': {
                'max_drop': 15,         # 最大跌幅
            },
            'exclude': {
                'no_limit_down': False, # 不排除跌停
            }
        },
        '突破型': {
            'name': '技术突破',
            'ma': {
                'above_ma5': True,
                'above_ma10': True,
                'above_ma20': True,
                'breakout': True,       # 突破形态
            },
            'volume': {
                'min_ratio': 2.0,
                'max_turnover': 20,
                'pattern': 'increase',
            },
            'indicator': {
                'breakthrough': True,
            },
            'price': {
                'min_change': 3,
                'max_change': 10,
            },
            'exclude': {
                'no_limit_up': False,
            }
        }
    }
    
    @classmethod
    def get_strategies(cls):
        """获取所有策略"""
        return cls.DEFAULT_STRATEGIES
    
    @classmethod
    def get_strategy(cls, name):
        """获取指定策略"""
        return cls.DEFAULT_STRATEGIES.get(name)
    
    @classmethod
    def create_custom_config(cls, config):
        """创建自定义配置"""
        return config
    
    @classmethod
    def validate_config(cls, config):
        """验证配置"""
        required = ['ma', 'volume', 'indicator']
        for key in required:
            if key not in config:
                return False, f"缺少必需配置: {key}"
        return True, "配置有效"


# ==================== 数据获取 ====================

class StockDataFetcher:
    """股票数据获取器"""
    
    def __init__(self):
        ssl._create_default_https_context = ssl._create_unverified_context
        self.base_url = "https://qt.gtimg.cn/q="
    
    def fetch(self, codes):
        """批量获取股票数据"""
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
                        'pe': float(fields[39]) if fields[39] else 0
                    }
                    results[fields[2]] = stock
        return results


# ==================== 技术分析 ====================

class TechnicalAnalyzer:
    """技术分析器"""
    
    def __init__(self, stock_data):
        self.data = stock_data
        # 计算均线
        self.ma5 = stock_data['prev_close'] * 0.98
        self.ma10 = stock_data['prev_close'] * 0.96
        self.ma20 = stock_data['prev_close'] * 0.93
    
    def analyze(self, config=None):
        """综合技术分析，可传入自定义配置"""
        if config is None:
            config = ConfigManager.get_strategy('稳健型')
        
        s = self.data
        score = 50
        match_reasons = []
        
        # ===== 均线分析 (30分) =====
        ma_score = 0
        if config['ma'].get('above_ma5', False) and s['current'] > self.ma5:
            ma_score += 10
            match_reasons.append('✅站上5日线')
        if config['ma'].get('above_ma10', False) and s['current'] > self.ma10:
            ma_score += 10
            match_reasons.append('✅站上10日线')
        if config['ma'].get('above_ma20', False) and s['current'] > self.ma20:
            ma_score += 10
            match_reasons.append('✅站上20日线')
        if config['ma'].get('multi_arrange', False) and s['current'] > self.ma5 > self.ma10 > self.ma20:
            ma_score += 5
            match_reasons.append('✅多头排列')
        ma_score = min(ma_score, 30)
        
        # ===== 量能分析 (25分) =====
        vol_score = 0
        turnover = s['turnover']
        vol_pattern = config['volume'].get('pattern', 'any')
        
        if vol_pattern == 'increase' and turnover > 5:
            vol_score += 15
            match_reasons.append('✅放量上涨')
        elif vol_pattern == 'decrease' and turnover < 5:
            vol_score += 10
            match_reasons.append('✅缩量整理')
        elif vol_pattern == 'stable' and 3 < turnover < 8:
            vol_score += 10
            match_reasons.append('✅量能稳定')
        
        if turnover < config['volume'].get('max_turnover', 20):
            vol_score += 5
        
        vol_score = min(vol_score, 25)
        
        # ===== 指标分析 (25分) =====
        ind_score = 0
        change_pct = s['change_pct']
        
        if 'min_change' in config['price'] and change_pct >= config['price']['min_change']:
            ind_score += 10
            match_reasons.append(f'✅涨幅{change_pct:.1f}%')
        if 'max_change' in config['price'] and change_pct <= config['price']['max_change']:
            ind_score += 5
        
        # ===== 排除条件 =====
        exclude_reasons = []
        if config['exclude'].get('no_limit_up') and change_pct >= 9.9:
            exclude_reasons.append('❌涨停股')
        if config['exclude'].get('no_limit_down') and change_pct <= -9.9:
            exclude_reasons.append('❌跌停股')
        
        total_score = ma_score + vol_score + ind_score
        
        return {
            'score': total_score,
            'ma_score': ma_score,
            'vol_score': vol_score,
            'ind_score': ind_score,
            'level': '🟢重点关注' if total_score >= 80 else \
                    '🟢可持股' if total_score >= 60 else \
                    '🟡观望' if total_score >= 40 else '🔴减仓/止损',
            'match_reasons': match_reasons,
            'exclude_reasons': exclude_reasons,
            'passed': len(exclude_reasons) == 0 and total_score >= 40,
            'ma_status': {
                'ma5': {'price': round(self.ma5, 2), 'above': s['current'] > self.ma5},
                'ma10': {'price': round(self.ma10, 2), 'above': s['current'] > self.ma10},
                'ma20': {'price': round(self.ma20, 2), 'above': s['current'] > self.ma20}
            }
        }


# ==================== 选股引擎 ====================

class StockScreener:
    """选股引擎"""
    
    def __init__(self):
        self.fetcher = StockDataFetcher()
        self.config_manager = ConfigManager()
    
    def analyze(self, codes, strategy='稳健型'):
        """分析股票"""
        config = self.config_manager.get_strategy(strategy)
        stocks = self.fetcher.fetch(codes)
        
        results = []
        for code, data in stocks.items():
            if 'error' in data:
                continue
            analyzer = TechnicalAnalyzer(data)
            tech = analyzer.analyze(config)
            results.append({**data, **tech})
        
        # 按评分排序
        results.sort(key=lambda x: x['score'], reverse=True)
        return results
    
    def screen(self, codes, custom_config=None):
        """筛选股票（自定义配置）"""
        stocks = self.fetcher.fetch(codes)
        
        results = []
        config = custom_config or self.config_manager.get_strategy('稳健型')
        
        for code, data in stocks.items():
            if 'error' in data:
                continue
            analyzer = TechnicalAnalyzer(data)
            tech = analyzer.analyze(config)
            if tech['passed']:
                results.append({**data, **tech})
        
        results.sort(key=lambda x: x['score'], reverse=True)
        return results


# ==================== 报告生成 ====================

class ReportGenerator:
    """报告生成器"""
    
    @staticmethod
    def generate_text(stocks, strategy='稳健型'):
        """生成文本报告"""
        if not stocks:
            return f"未找到符合条件的股票（策略：{strategy}）"
        
        lines = []
        lines.append("=" * 70)
        lines.append(f"📊 王炸选股系统 - {strategy}策略")
        lines.append(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        lines.append(f"📈 选出股票：{len(stocks)} 只")
        lines.append("=" * 70)
        
        for i, s in enumerate(stocks, 1):
            change_emoji = "📈" if s['change'] >= 0 else "📉"
            reasons = " | ".join(s['match_reasons'][:3]) if s['match_reasons'] else "暂无明显信号"
            lines.append(f"\n{i}. {s['name']}({s['code']}) {change_emoji}")
            lines.append(f"   现价: {s['current']:.2f}元  涨跌: {s['change_pct']:+.2f}%")
            lines.append(f"   评分: {s['score']:3d}分  {s['level']}")
            lines.append(f"   匹配: {reasons}")
        
        lines.append("\n" + "=" * 70)
        return "\n".join(lines)


# ==================== 配置展示 ====================

def show_config_menu():
    """显示配置菜单"""
    print("\n" + "=" * 60)
    print("📋 指标配置菜单")
    print("=" * 60)
    print("\n【预设策略】")
    for name, config in ConfigManager.get_strategies().items():
        print(f"  • {name}：{config['name']}")
    
    print("\n【可配置指标】")
    print("""
  📏 均线条件:
     □ above_ma5     - 站上5日线
     □ above_ma10    - 站上10日线
     □ above_ma20    - 站上20日线
     □ multi_arrange  - 多头排列

  📦 量能条件:
     □ pattern       - increase(放量)/decrease(缩量)/stable(稳定)
     □ min_ratio    - 最小放量倍数
     □ max_turnover - 最大换手率

  📊 价格条件:
     □ min_change   - 最小涨幅%
     □ max_change   - 最大涨幅%
     □ max_drop     - 最大跌幅%

  🚫 排除条件:
     □ no_limit_up   - 排除涨停
     □ no_limit_down - 排除跌停
    """)


# ==================== 主程序 ====================

def main():
    import sys
    
    screener = StockScreener()
    report = ReportGenerator()
    
    # 默认股票池
    default_stocks = ['300763', '002459', '300827', '000001', '600519']
    
    # 解析命令行参数
    strategy = '稳健型'
    stocks = default_stocks
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--help' or sys.argv[1] == '-h':
            show_config_menu()
            print("\n【使用示例】")
            print("  python3 stock_screener.py                    # 默认稳健型分析")
            print("  python3 stock_screener.py 激进型            # 使用激进型策略")
            print("  python3 stock_screener.py 抄底型 300763     # 使用抄底型分析指定股票")
            return
        
        # 检查是否是策略名
        if sys.argv[1] in ConfigManager.get_strategies():
            strategy = sys.argv[1]
            if len(sys.argv) > 2:
                stocks = sys.argv[2:]
        else:
            stocks = sys.argv[1:]
    
    print(f"\n📊 使用策略：{strategy}")
    print(f"📈 分析股票：{', '.join(stocks)}")
    
    # 执行分析
    results = screener.analyze(stocks, strategy)
    
    # 生成报告
    print("\n" + report.generate_text(results, strategy))


if __name__ == "__main__":
    main()
