#!/usr/bin/env python3
"""
王炸智能选股系统 - 完整可配置版 V2.0
✅ 月线/周线/日线
✅ 双金在零轴之上
✅ 量价关系匹配
✅ 实时监测
"""

import urllib.request
import ssl
import json
import time
from datetime import datetime, timedelta
from collections import deque

# ==================== 高级配置管理 ====================

class AdvancedConfigManager:
    """高级配置管理器"""
    
    # 完整策略配置
    STRATEGIES = {
        '激进型': {
            'name': '激进型短线',
            'description': '短线强势策略',
            'ma': {
                'day': {'ma5': True, 'ma10': True, 'ma20': True},      # 日线
                'week': {'ma5': False, 'ma10': True, 'ma20': False},  # 周线
                'month': {'ma5': False, 'ma10': False, 'ma20': False}, # 月线
                'multi_arrange': {'day': True, 'week': False, 'month': False},
            },
            'kdj': {
                'golden_cross_above_zero': False,  # 双金在零轴上
                'dead_cross_below_zero': False,    # 双死在零轴下
                'j_above_80': False,               # J值超买
                'j_below_20': False,               # J值超卖
            },
            'macd': {
                'above_zero': False,               # MACD在零轴上
                'golden_cross': False,              # MACD金叉
                'diff_below_zero': False,           # DIFF在零轴下
            },
            'volume_price': {
                'enabled': True,
                'patterns': ['increase', 'explosion'],  # 价升量增、暴量
                'match_ratio': 0.8,                 # 匹配度要求
                '背离检测': False,
            },
            'price': {'min_change': 2, 'max_change': 10},
            'exclude': {'no_limit_up': True, 'no_limit_down': True},
        },
        '稳健型': {
            'name': '稳健型中线',
            'description': '中线趋势策略',
            'ma': {
                'day': {'ma5': True, 'ma10': True, 'ma20': True},
                'week': {'ma5': True, 'ma10': True, 'ma20': True},
                'month': {'ma5': True, 'ma10': True, 'ma20': False},
                'multi_arrange': {'day': True, 'week': True, 'month': False},
            },
            'kdj': {
                'golden_cross_above_zero': True,   # ✅ 双金在零轴上
                'dead_cross_below_zero': False,
                'j_above_80': False,
                'j_below_20': False,
            },
            'macd': {
                'above_zero': True,                 # ✅ MACD在零轴上
                'golden_cross': True,               # ✅ MACD金叉
                'diff_below_zero': False,
            },
            'volume_price': {
                'enabled': True,
                'patterns': ['increase', 'stable', 'gradual'],
                'match_ratio': 0.7,
                '背离检测': True,                   # ✅ 量价背离检测
            },
            'price': {'min_change': -3, 'max_change': 5},
            'exclude': {'no_limit_up': True, 'no_limit_down': True},
        },
        '抄底型': {
            'name': '超跌反弹',
            'description': '左侧交易策略',
            'ma': {
                'day': {'ma5': False, 'ma10': False, 'ma20': True},
                'week': {'ma5': False, 'ma10': False, 'ma20': False},
                'month': {'ma5': False, 'ma10': False, 'ma20': False},
                'multi_arrange': {'day': False, 'week': False, 'month': False},
                'near_ma20': {'day': True, 'week': False},  # 接近20日线
            },
            'kdj': {
                'golden_cross_above_zero': False,
                'dead_cross_below_zero': True,     # 双死在零轴下
                'j_above_80': False,
                'j_below_20': True,                # J值超卖
            },
            'macd': {
                'above_zero': False,                # MACD在零轴下
                'golden_cross': True,               # 底部金叉
                'diff_below_zero': True,            # DIFF在零轴下
            },
            'volume_price': {
                'enabled': True,
                'patterns': ['decrease', 'bottom_volume'],  # 缩量、底部放量
                'match_ratio': 0.6,
                '背离检测': True,
            },
            'price': {'max_drop': 15},
            'exclude': {'no_limit_down': False},    # 不排除跌停
        },
        '突破型': {
            'name': '技术突破',
            'description': '右侧交易策略',
            'ma': {
                'day': {'ma5': True, 'ma10': True, 'ma20': True},
                'week': {'ma5': True, 'ma10': True, 'ma20': True},
                'month': {'ma5': True, 'ma10': True, 'ma20': True},
                'multi_arrange': {'day': True, 'week': True, 'month': True},  # 多周期多头
                'breakout': True,
            },
            'kdj': {
                'golden_cross_above_zero': True,    # ✅ 双金在零轴上
                'dead_cross_below_zero': False,
                'j_above_80': True,                # J值突破80
                'j_below_20': False,
            },
            'macd': {
                'above_zero': True,                 # ✅ MACD在零轴上
                'golden_cross': True,               # ✅ MACD金叉
                'diff_below_zero': False,
            },
            'volume_price': {
                'enabled': True,
                'patterns': ['explosion', 'continuous'],  # 暴量、持续放量
                'match_ratio': 0.8,
                '背离检测': False,
            },
            'price': {'min_change': 3, 'max_change': 10},
            'exclude': {'no_limit_up': False},      # 不排除涨停
        },
    }
    
    @classmethod
    def get_strategies(cls):
        return cls.STRATEGIES
    
    @classmethod
    def get_strategy(cls, name):
        return cls.STRATEGIES.get(name)
    
    @classmethod
    def create_custom(cls, **kwargs):
        """创建自定义配置"""
        return kwargs


# ==================== K线历史数据获取 ====================

class HistoryDataFetcher:
    """历史K线数据获取器（支持日/周/月线）"""
    
    def __init__(self):
        ssl._create_default_https_context = ssl._create_unverified_context
    
    def fetch_day(self, code, count=60):
        """获取日K线"""
        return self._fetch_ifzq(code, 'day', count)
    
    def fetch_week(self, code, count=60):
        """获取周K线"""
        return self._fetch_ifzq(code, 'week', count)
    
    def fetch_month(self, code, count=60):
        """获取月K线"""
        return self._fetch_ifzq(code, 'month', count)
    
    def fetch_all(self, code):
        """获取所有周期K线"""
        return {
            'day': self.fetch_day(code),
            'week': self.fetch_week(code),
            'month': self.fetch_month(code),
        }
    

    
    # 腾讯API
    def _fetch_ifzq(self, code, period, count=60):
        """使用ifzq API获取K线"""
        try:
            if code.startswith('6'):
                symbol = f"sh{code}"
            else:
                symbol = f"sz{code}"
            
            url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={symbol},{period},,,{count},qfq"
            
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            response = urllib.request.urlopen(req, timeout=10)
            data = response.read().decode('utf-8')
            
            result = json.loads(data)
            
            # 正确的路径: data.sz300763.qfqday 或 data.sh600519.qfqday
            key = symbol  # e.g., 'sz300763'
            stock_data = result.get('data', {}).get(key, {})
            
            # 尝试获取复权数据
            for pk in ['qfqday', 'day']:
                if pk in stock_data:
                    raw = stock_data[pk]
                    if isinstance(raw, list):
                        return self._parse_kline(raw)
                    elif isinstance(raw, dict):
                        return self._parse_kline(raw.get('data', []))
            
            return []
        except Exception as e:
            print(f"ifzq获取{period}线失败: {e}")
            return []
    
    def _parse_kline(self, raw_data):
        """解析K线数据"""
        klines = []
        if isinstance(raw_data, list):
            for item in raw_data:
                if isinstance(item, list) and len(item) >= 5:
                    klines.append({
                        'date': str(item[0]),
                        'open': float(item[1]),
                        'close': float(item[2]),
                        'high': float(item[3]),
                        'low': float(item[4]),
                        'volume': float(item[5]) if len(item) > 5 else 0,
                    })
        return klines


# ==================== 技术指标计算 ====================

class IndicatorCalculator:
    """技术指标计算器"""
    
    @staticmethod
    def calculate_ma(klines, period=5):
        """计算均线"""
        if len(klines) < period:
            return None
        closes = [k['close'] for k in klines]
        return sum(closes[-period:]) / period
    
    @staticmethod
    def calculate_ma_series(klines, period=5):
        """计算均线序列"""
        result = []
        for i in range(len(klines)):
            if i < period - 1:
                result.append(None)
            else:
                closes = [k['close'][j] for j in range(i-period+1, i+1)]
                result.append(sum(closes) / period)
        return result
    
    @staticmethod
    def calculate_kdj(klines, n=9, m1=3, m2=3):
        """计算KDJ"""
        if len(klines) < n:
            return {'k': 50, 'd': 50, 'j': 50, 'cross': None}
        
        # 计算RSV
        rsv_list = []
        for i in range(n-1, len(klines)):
            highs = [klines[j]['high'] for j in range(i-n+1, i+1)]
            lows = [klines[j]['low'] for j in range(i-n+1, i+1)]
            high = max(highs)
            low = min(lows)
            close = klines[i]['close']
            
            if high == low:
                rsv = 50
            else:
                rsv = (close - low) / (high - low) * 100
            rsv_list.append(rsv)
        
        # 计算K、D、J
        k_val = 50
        d_val = 50
        
        k_series = [k_val]
        d_series = [d_val]
        
        for rsv in rsv_list:
            k_val = (m1 - 1) / m1 * k_val + 1 / m1 * rsv
            d_val = (m2 - 1) / m2 * d_val + 1 / m2 * k_val
            j_val = 3 * k_val - 2 * d_val
            k_series.append(k_val)
            d_series.append(d_val)
        
        current_k = k_series[-1]
        current_d = d_series[-1]
        current_j = 3 * current_k - 2 * current_d
        
        # 检测金叉死叉
        if len(k_series) > 1:
            prev_k = k_series[-2]
            prev_d = d_series[-2]
            
            if prev_k < prev_d and current_k > current_d:
                cross = 'golden'  # 金叉
            elif prev_k > prev_d and current_k < current_d:
                cross = 'dead'    # 死叉
            else:
                cross = None
        else:
            cross = None
        
        return {
            'k': current_k,
            'd': current_d,
            'j': current_j,
            'cross': cross,
        }
    
    @staticmethod
    def calculate_macd(klines, short=12, long=26, mid=9):
        """计算MACD"""
        if len(klines) < long:
            return {'dif': 0, 'dea': 0, 'macd': 0, 'cross': None, 'above_zero': True}
        
        closes = [k['close'] for k in klines]
        
        # 计算EMA
        def ema(data, period):
            result = [data[0]]
            multiplier = 2 / (period + 1)
            for i in range(1, len(data)):
                result.append((data[i] - result[-1]) * multiplier + result[-1])
            return result
        
        ema_short = ema(closes, short)
        ema_long = ema(closes, long)
        
        # 计算DIF和DEA
        dif = [s - l for s, l in zip(ema_short, ema_long)]
        
        dea = [dif[0]]
        multiplier = 2 / (mid + 1)
        for i in range(1, len(dif)):
            dea.append((dif[i] - dea[-1]) * multiplier + dea[-1])
        
        # 计算MACD柱
        macd = [(d - de) * 2 for d, de in zip(dif, dea)]
        
        current_dif = dif[-1]
        current_dea = dea[-1]
        current_macd = macd[-1]
        
        # 检测金叉死叉
        if len(dif) > 1:
            if dif[-2] < dea[-2] and dif[-1] > dea[-1]:
                cross = 'golden'
            elif dif[-2] > dea[-2] and dif[-1] < dea[-1]:
                cross = 'dead'
            else:
                cross = None
        else:
            cross = None
        
        return {
            'dif': current_dif,
            'dea': current_dea,
            'macd': current_macd,
            'cross': cross,
            'above_zero': current_dif > 0,  # DIF在零轴上
        }
    
    @staticmethod
    def detect_double_gold(kdj, macd):
        """检测双金（KDJ金叉 + MACD金叉，且都在零轴上）"""
        kdj_golden = kdj['cross'] == 'golden'
        macd_golden = macd['cross'] == 'golden'
        macd_above_zero = macd['above_zero']
        
        return {
            'is_double_gold': kdj_golden and macd_golden and macd_above_zero,
            'kdj_golden': kdj_golden,
            'macd_golden': macd_golden,
            'macd_above_zero': macd_above_zero,
            'description': '双金共振' if (kdj_golden and macd_golden) else 
                          'KDJ金叉' if kdj_golden else 
                          'MACD金叉' if macd_golden else '无信号',
        }
    
    @staticmethod
    def analyze_volume_price(klines, current_price, current_volume):
        """分析量价关系"""
        if len(klines) < 5:
            return {'pattern': 'unknown', 'match': False, '背离': False}
        
        # 最近5天的量价数据
        recent = klines[-5:]
        
        # 计算平均成交量
        avg_volume = sum([k['volume'] for k in recent[:-1]]) / len(recent[:-1])
        today_volume = recent[-1]['volume']
        
        # 今天的价格变化
        price_change = (recent[-1]['close'] - recent[-2]['close']) / recent[-2]['close'] * 100 if len(recent) > 1 else 0
        
        # 放量倍数
        volume_ratio = today_volume / avg_volume if avg_volume > 0 else 1
        
        # 判断量价模式
        pattern = None
        pattern_score = 0
        
        # 价升量增
        if price_change > 0 and volume_ratio > 1.2:
            pattern = 'increase'
            pattern_score = 1.0
        
        # 价升量缩（背离预警）
        elif price_change > 0 and volume_ratio < 0.8:
            pattern = '背离warning'
        
        # 价跌量增
        elif price_change < 0 and volume_ratio > 1.3:
            pattern = 'decrease_increase'  # 可能是出货
            pattern_score = 0.5
        
        # 价跌量缩
        elif price_change < 0 and volume_ratio < 0.8:
            pattern = 'decrease_decrease'
            pattern_score = 0.8
        
        # 暴量
        elif volume_ratio > 2.0:
            pattern = 'explosion'
            pattern_score = 1.0
        
        # 底部放量
        elif volume_ratio > 1.5 and price_change < 0:
            pattern = 'bottom_volume'
            pattern_score = 0.7
        
        # 持续放量
        elif all([k['volume'] > avg_volume * 0.8 for k in recent]):
            pattern = 'continuous'
            pattern_score = 0.9
        
        # 量价背离检测
        背离 = False
        if len(recent) >= 5:
            # 检查价格创新高但量能跟不上
            if recent[-1]['close'] > max([k['close'] for k in recent[:-1]]) and volume_ratio < 1.0:
                背离 = True
            # 检查价格新低但量能放大（底部信号）
            elif recent[-1]['close'] < min([k['close'] for k in recent[:-1]]) and volume_ratio > 1.3:
                背离 = True
        
        return {
            'pattern': pattern or 'stable',
            'volume_ratio': round(volume_ratio, 2),
            'price_change': round(price_change, 2),
            'match': pattern_score >= 0.7,
            'match_score': pattern_score,
            '背离': 背离,
            'avg_volume': avg_volume,
            'today_volume': today_volume,
        }


# ==================== 实时行情获取 ====================

class RealtimeDataFetcher:
    """实时行情获取器"""
    
    def __init__(self):
        ssl._create_default_https_context = ssl._create_unverified_context
        self.base_url = "https://qt.gtimg.cn/q="
    
    def fetch(self, codes):
        """批量获取实时数据"""
        if isinstance(codes, str):
            codes = [codes]
        
        query = ",".join([self._format_code(c) for c in codes])
        url = f"{self.base_url}{query}"
        
        try:
            response = urllib.request.urlopen(url, timeout=5)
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
                if len(fields) > 40:
                    results[fields[2]] = {
                        'name': fields[1],
                        'code': fields[2],
                        'current': float(fields[3]),
                        'prev_close': float(fields[4]),
                        'open': float(fields[5]),
                        'volume': int(fields[36]),
                        'amount': float(fields[37]) / 100000000,
                        'turnover': float(fields[38]),
                        'high': float(fields[33]),
                        'low': float(fields[34]),
                        'change': float(fields[3]) - float(fields[4]),
                        'change_pct': (float(fields[3]) - float(fields[4])) / float(fields[4]) * 100,
                        'time': fields[30] if len(fields) > 30 else '',
                    }
        return results


# ==================== 实时监测器 ====================

class StockMonitor:
    """股票实时监测器"""
    
    def __init__(self, codes, config, interval=5):
        """
        初始化监测器
        :param codes: 股票代码列表
        :param config: 选股配置
        :param interval: 检测间隔（秒）
        """
        self.codes = codes
        self.config = config
        self.interval = interval
        self.realtime = RealtimeDataFetcher()
        self.history = HistoryDataFetcher()
        self.baseline = {}  # 基准数据
        
    def start(self, duration=None, price_alert=True, change_alert=True):
        """
        启动实时监测
        :param duration: 监测时长（秒），None表示一直运行
        :param price_alert: 价格预警
        :param change_alert: 涨跌幅预警
        """
        print(f"\n🔴 开始实时监测 {len(self.codes)} 只股票")
        print(f"   检测间隔: {self.interval}秒")
        print(f"   价格预警: {'开启' if price_alert else '关闭'}")
        print(f"   涨跌幅预警: {'开启' if change_alert else '关闭'}")
        print("-" * 60)
        
        start_time = time.time()
        iteration = 0
        
        while True:
            iteration += 1
            current_time = time.time()
            
            # 检查时长限制
            if duration and (current_time - start_time) > duration:
                print(f"\n✅ 监测结束，共运行 {int(duration)} 秒")
                break
            
            # 获取实时数据
            stocks = self.realtime.fetch(self.codes)
            
            # 获取历史数据（用于指标计算）
            alerts = []
            
            for code, data in stocks.items():
                if 'error' in data:
                    continue
                
                # 检测预警
                if price_alert:
                    if code in self.baseline:
                        baseline = self.baseline[code]
                        price_change = abs(data['current'] - baseline['current']) / baseline['current'] * 100
                        
                        if price_change >= 1.0:  # 价格变动超过1%
                            alerts.append({
                                'type': 'price',
                                'code': code,
                                'name': data['name'],
                                'message': f"价格变动 {price_change:+.2f}%",
                                'level': '🔴' if price_change >= 2 else '🟡',
                            })
                
                if change_alert:
                    # 涨跌幅预警
                    if data['change_pct'] >= 5:
                        alerts.append({
                            'type': 'up',
                            'code': code,
                            'name': data['name'],
                            'message': f"涨幅 {data['change_pct']:+.2f}%",
                            'level': '🚀',
                        })
                    elif data['change_pct'] <= -5:
                        alerts.append({
                            'type': 'down',
                            'code': code,
                            'name': data['name'],
                            'message': f"跌幅 {data['change_pct']:+.2f}%",
                            'level': '⚠️',
                        })
                
                # 更新基准
                if code not in self.baseline:
                    self.baseline[code] = data.copy()
            
            # 打印预警
            if alerts:
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 第{iteration}次检测")
                for alert in alerts:
                    print(f"  {alert['level']} {alert['name']}({alert['code']}) - {alert['message']}")
            
            time.sleep(self.interval)


# ==================== 综合分析引擎 ====================

class ComprehensiveAnalyzer:
    """综合分析引擎"""
    
    def __init__(self):
        self.history = HistoryDataFetcher()
        self.realtime = RealtimeDataFetcher()
        self.calculator = IndicatorCalculator()
        self.config_manager = AdvancedConfigManager()
    
    def analyze(self, code, strategy='稳健型'):
        """综合分析单只股票"""
        config = self.config_manager.get_strategy(strategy)
        
        # 获取实时数据
        realtime_data = self.realtime.fetch(code)
        if not realtime_data or 'error' in realtime_data:
            return {'error': f'获取实时数据失败: {code}'}
        
        # 获取历史K线
        klines = self.history.fetch_all(code)
        
        results = {
            'code': code,
            'name': realtime_data[code]['name'],
            'realtime': realtime_data[code],
            'strategy': strategy,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        }
        
        # ===== 分析各周期 =====
        analysis = {}
        
        for period in ['day', 'week', 'month']:
            if klines[period] and len(klines[period]) > 30:
                period_klines = klines[period]
                
                # 计算均线
                ma5 = self.calculator.calculate_ma(period_klines, 5)
                ma10 = self.calculator.calculate_ma(period_klines, 10)
                ma20 = self.calculator.calculate_ma(period_klines, 20)
                
                # KDJ
                kdj = self.calculator.calculate_kdj(period_klines)
                
                # MACD
                macd = self.calculator.calculate_macd(period_klines)
                
                # 双金检测
                double_gold = self.calculator.detect_double_gold(kdj, macd)
                
                current_price = period_klines[-1]['close']
                
                analysis[period] = {
                    'ma': {
                        'ma5': round(ma5, 2) if ma5 else None,
                        'ma10': round(ma10, 2) if ma10 else None,
                        'ma20': round(ma20, 2) if ma20 else None,
                        'above_ma5': current_price > ma5 if ma5 else False,
                        'above_ma10': current_price > ma10 if ma10 else False,
                        'above_ma20': current_price > ma20 if ma20 else False,
                        'multi_arrange': current_price > ma5 > ma10 > ma20 if (ma5 and ma10 and ma20) else False,
                    },
                    'kdj': kdj,
                    'macd': macd,
                    'double_gold': double_gold,
                }
        
        results['analysis'] = analysis
        
        # ===== 量价关系 =====
        if klines['day'] and len(klines['day']) >= 5:
            vp = self.calculator.analyze_volume_price(
                klines['day'],
                realtime_data[code]['current'],
                realtime_data[code]['volume']
            )
            results['volume_price'] = vp
        
        # ===== 策略匹配评分 =====
        score = self._calculate_score(analysis, config, results.get('volume_price', {}))
        results['score'] = score
        
        # ===== 匹配原因 =====
        results['match_reasons'] = self._generate_reasons(analysis, config, results.get('volume_price', {}))
        
        return results
    
    def _calculate_score(self, analysis, config, volume_price):
        """计算匹配评分"""
        score = {'total': 0, 'ma': 0, 'kdj': 0, 'macd': 0, 'vp': 0}
        match_count = {'ma': 0, 'kdj': 0, 'macd': 0, 'vp': 0}
        total_checks = {'ma': 0, 'kdj': 0, 'macd': 0, 'vp': 0}
        
        # 日线均线分析
        if 'day' in analysis and analysis['day']:
            ma = analysis['day']['ma']
            cfg_ma = config['ma']['day']
            
            for key in ['ma5', 'ma10', 'ma20']:
                if cfg_ma.get(key):
                    total_checks['ma'] += 1
                    if ma.get(f'above_{key}'):
                        match_count['ma'] += 1
            
            # 多头排列
            if config['ma']['multi_arrange']['day']:
                total_checks['ma'] += 1
                if ma.get('multi_arrange'):
                    match_count['ma'] += 1
        
        # 周线月线加分
        for period in ['week', 'month']:
            if period in analysis and analysis[period]:
                ma = analysis[period]['ma']
                cfg_ma = config['ma'][period]
                
                for key in ['ma5', 'ma10', 'ma20']:
                    if cfg_ma.get(key):
                        total_checks['ma'] += 1
                        if ma.get(f'above_{key}'):
                            match_count['ma'] += 1
        
        score['ma'] = int(match_count['ma'] / max(total_checks['ma'], 1) * 30)
        
        # KDJ分析
        if 'day' in analysis and analysis['day']:
            kdj = analysis['day']['kdj']
            
            if config['kdj'].get('golden_cross_above_zero') and kdj['cross'] == 'golden':
                match_count['kdj'] += 1
            total_checks['kdj'] += 1
            
            if config['kdj'].get('j_below_20') and kdj['j'] < 20:
                match_count['kdj'] += 1
            if config['kdj'].get('j_above_80') and kdj['j'] > 80:
                match_count['kdj'] += 1
        
        score['kdj'] = int(match_count['kdj'] / max(total_checks['kdj'], 1) * 25)
        
        # MACD分析
        if 'day' in analysis and analysis['day']:
            macd = analysis['day']['macd']
            
            if config['macd'].get('above_zero') and macd['above_zero']:
                match_count['macd'] += 1
            total_checks['macd'] += 1
            
            if config['macd'].get('golden_cross') and macd['cross'] == 'golden':
                match_count['macd'] += 1
                total_checks['macd'] += 1
        
        score['macd'] = int(match_count['macd'] / max(total_checks['macd'], 1) * 25)
        
        # 量价分析
        if volume_price and config['volume_price']['enabled']:
            for pattern in config['volume_price']['patterns']:
                total_checks['vp'] += 1
                if pattern in ['increase', 'explosion', 'continuous'] and volume_price['pattern'] == pattern:
                    match_count['vp'] += 1
                elif pattern == 'decrease' and 'decrease' in volume_price['pattern']:
                    match_count['vp'] += 1
                elif pattern == 'stable' and volume_price['pattern'] == 'stable':
                    match_count['vp'] += 1
                elif pattern == 'bottom_volume' and volume_price['pattern'] == 'bottom_volume':
                    match_count['vp'] += 1
        
        if total_checks['vp'] > 0:
            score['vp'] = int(match_count['vp'] / total_checks['vp'] * 20)
        else:
            score['vp'] = 10
        
        score['total'] = score['ma'] + score['kdj'] + score['macd'] + score['vp']
        
        return score
    
    def _generate_reasons(self, analysis, config, volume_price):
        """生成匹配原因"""
        reasons = []
        
        # 均线原因
        if 'day' in analysis:
            ma = analysis['day']['ma']
            if ma.get('multi_arrange'):
                reasons.append('✅日线多头排列')
            if ma.get('above_ma20'):
                reasons.append('✅站上20日线')
        
        if 'week' in analysis and analysis['week']['ma'].get('above_ma20'):
            reasons.append('✅周线站上20日线')
        
        if 'month' in analysis and analysis['month']['ma'].get('above_ma5'):
            reasons.append('✅月线多头')
        
        # 双金检测
        if 'day' in analysis:
            dg = analysis['day']['double_gold']
            if dg['is_double_gold']:
                reasons.append('🔥双金共振（零轴上）')
            elif dg['kdj_golden']:
                reasons.append('📈KDJ金叉')
            elif dg['macd_golden']:
                reasons.append('📈MACD金叉')
        
        # MACD零轴
        if 'day' in analysis and analysis['day']['macd']['above_zero']:
            reasons.append('✅MACD在零轴上')
        
        # 量价
        if volume_price:
            if volume_price['pattern'] == 'increase':
                reasons.append('📊价升量增')
            elif volume_price['pattern'] == 'explosion':
                reasons.append('🔥成交量暴增')
            elif volume_price['pattern'] == '背离warning':
                reasons.append('⚠️量价背离')
        
        return reasons


# ==================== 选股引擎 ====================

class AdvancedScreener:
    """高级选股引擎"""
    
    def __init__(self):
        self.analyzer = ComprehensiveAnalyzer()
        self.config_manager = AdvancedConfigManager()
    
    def screen(self, codes, strategy='稳健型', min_score=60):
        """筛选股票"""
        results = []
        for code in codes:
            try:
                result = self.analyzer.analyze(code, strategy)
                if 'error' not in result and result['score']['total'] >= min_score:
                    results.append(result)
            except Exception as e:
                print(f"分析 {code} 失败: {e}")
        
        # 按评分排序
        results.sort(key=lambda x: x['score']['total'], reverse=True)
        return results
    
    def analyze(self, code, strategy='稳健型'):
        """分析单只股票"""
        return self.analyzer.analyze(code, strategy)


# ==================== 报告生成 ====================

class ReportGenerator:
    """报告生成器"""
    
    @staticmethod
    def generate_text(results, strategy='稳健型'):
        """生成文本报告"""
        if not results:
            return f"未找到符合条件的股票（策略：{strategy}）"
        
        lines = []
        lines.append("=" * 80)
        lines.append(f"📊 王炸选股系统 V2.0 - {strategy}策略")
        lines.append(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"📈 选出股票：{len(results)} 只")
        lines.append("=" * 80)
        
        for i, r in enumerate(results, 1):
            s = r['realtime']
            score = r['score']
            change_emoji = "📈" if s['change'] >= 0 else "📉"
            level = '🟢重点' if score['total'] >= 80 else '🟢可持' if score['total'] >= 60 else '🟡观望'
            
            lines.append(f"\n{i}. {r['name']}({r['code']}) {change_emoji}")
            lines.append(f"   现价: {s['current']:.2f}元  涨跌: {s['change_pct']:+.2f}%  {level}")
            lines.append(f"   评分: {score['total']}分 (均线{score['ma']} + KDJ{score['kdj']} + MACD{score['macd']} + 量价{score['vp']})")
            
            # 显示分析详情
            if 'analysis' in r and 'day' in r['analysis']:
                day = r['analysis']['day']
                lines.append(f"   日线: MA5={day['ma']['ma5']} MA10={day['ma']['ma10']} MA20={day['ma']['ma20']}")
                lines.append(f"   KDJ: K={day['kdj']['k']:.1f} D={day['kdj']['d']:.1f} J={day['kdj']['j']:.1f} [{day['kdj']['cross'] or '无交叉'}]")
                lines.append(f"   MACD: DIF={day['macd']['dif']:.3f} DEA={day['macd']['dea']:.3f} [零轴{'上' if day['macd']['above_zero'] else '下'}]")
            
            # 显示量价
            if 'volume_price' in r:
                vp = r['volume_price']
                lines.append(f"   量价: {vp['pattern']} 放量{vp['volume_ratio']:.1f}倍 [{'有背离' if vp['背离'] else '正常'}]")
            
            # 显示匹配原因
            if r['match_reasons']:
                lines.append(f"   信号: {' | '.join(r['match_reasons'][:3])}")
        
        lines.append("\n" + "=" * 80)
        return "\n".join(lines)
    
    @staticmethod
    def generate_html(results, strategy='稳健型'):
        """生成HTML报告"""
        html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>王炸选股报告 - {strategy}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: linear-gradient(135deg, #1a1a2e, #16213e); min-height: 100vh; color: #fff; padding: 20px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{ text-align: center; padding: 30px; background: linear-gradient(135deg, #0f3460, #16213e); border-radius: 16px; margin-bottom: 20px; }}
        .header h1 {{ font-size: 2em; background: linear-gradient(135deg, #00d4ff, #7c3aed); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        .header .meta {{ display: flex; justify-content: center; gap: 20px; margin-top: 15px; flex-wrap: wrap; }}
        .header .meta-item {{ background: rgba(255,255,255,0.1); padding: 6px 15px; border-radius: 15px; font-size: 0.9em; }}
        .section {{ background: rgba(255,255,255,0.05); border-radius: 16px; padding: 20px; margin-bottom: 15px; border: 1px solid rgba(255,255,255,0.1); }}
        .section h2 {{ font-size: 1.2em; margin-bottom: 15px; display: flex; align-items: center; gap: 10px; }}
        .stock-card {{ background: rgba(255,255,255,0.05); border-radius: 12px; padding: 18px; margin-bottom: 12px; border-left: 4px solid; }}
        .stock-card.green {{ border-color: #22c55e; }}
        .stock-card.yellow {{ border-color: #eab308; }}
        .stock-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }}
        .stock-name {{ font-size: 1.1em; font-weight: bold; }}
        .stock-code {{ color: #a0a0a0; font-size: 0.85em; }}
        .stock-price {{ text-align: right; }}
        .stock-price .price {{ font-size: 1.3em; font-weight: bold; }}
        .stock-price .change {{ color: #22c55e; }}
        .score-bar {{ height: 8px; background: rgba(255,255,255,0.1); border-radius: 4px; overflow: hidden; margin: 10px 0; }}
        .score-fill {{ height: 100%; border-radius: 4px; transition: width 0.3s; }}
        .score-detail {{ display: flex; gap: 15px; flex-wrap: wrap; margin-top: 10px; font-size: 0.85em; }}
        .score-item {{ background: rgba(255,255,255,0.05); padding: 6px 12px; border-radius: 8px; }}
        .signal {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
        .signal-tag {{ padding: 4px 10px; border-radius: 12px; font-size: 0.8em; }}
        .signal-tag.green {{ background: rgba(34,197,94,0.2); color: #22c55e; }}
        .signal-tag.blue {{ background: rgba(0,212,255,0.2); color: #00d4ff; }}
        .signal-tag.purple {{ background: rgba(124,58,237,0.2); color: #a855f7; }}
        .signal-tag.red {{ background: rgba(239,68,68,0.2); color: #ef4444; }}
        .signal-tag.orange {{ background: rgba(245,158,11,0.2); color: #f59e0b; }}
        .indicator-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-top: 10px; }}
        .indicator {{ background: rgba(255,255,255,0.03); padding: 10px; border-radius: 8px; font-size: 0.85em; }}
        .indicator-label {{ color: #a0a0a0; margin-bottom: 3px; }}
        .indicator-value {{ font-weight: bold; }}
        .level {{ display: inline-block; padding: 4px 12px; border-radius: 12px; font-size: 0.85em; }}
        .level.high {{ background: rgba(34,197,94,0.2); color: #22c55e; }}
        .level.medium {{ background: rgba(234,179,8,0.2); color: #eab308; }}
        .level.low {{ background: rgba(239,68,68,0.2); color: #ef4444; }}
        .empty {{ text-align: center; padding: 50px; color: #a0a0a0; }}
    </style>
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 王炸选股报告 V2.0</h1>
            <p style="color: #a0a0a0; margin-top: 8px;">{strategy}策略</p>
            <div class="meta">
                <span class="meta-item">📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}</span>
                <span class="meta-item">📈 {len(results)} 只股票</span>
            </div>
        </div>
"""
        
        if not results:
            html += '<div class="empty">未找到符合条件的股票</div>'
        else:
            for i, r in enumerate(results, 1):
                s = r['realtime']
                score = r['score']
                change_class = 'green' if s['change'] >= 0 else 'red'
                level_class = 'high' if score['total'] >= 80 else 'medium' if score['total'] >= 60 else 'low'
                level_text = '🟢重点关注' if score['total'] >= 80 else '🟢可持股' if score['total'] >= 60 else '🟡观望'
                
                html += f'''
        <div class="section">
            <div class="stock-card {"green" if score['total'] >= 60 else "yellow"}">
                <div class="stock-header">
                    <div>
                        <div class="stock-name">{i}. {r['name']}</div>
                        <div class="stock-code">{r['code']}</div>
                    </div>
                    <div class="stock-price">
                        <div class="price">{s['current']:.2f}</div>
                        <div class="change" style="color: {'#22c55e' if s['change'] >= 0 else '#ef4444'};">{s['change_pct']:+.2f}%</div>
                    </div>
                </div>
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span class="level {level_class}">{level_text}</span>
                    <strong>总分: {score['total']}分</strong>
                </div>
                <div class="score-bar">
                    <div class="score-fill" style="width:{score['total']}%;background:linear-gradient(90deg, #22c55e, #00d4ff);"></div>
                </div>
                <div class="score-detail">
                    <div class="score-item">均线 {score['ma']}分</div>
                    <div class="score-item">KDJ {score['kdj']}分</div>
                    <div class="score-item">MACD {score['macd']}分</div>
                    <div class="score-item">量价 {score['vp']}分</div>
                </div>
'''
                
                # 显示指标详情
                if 'analysis' in r and 'day' in r['analysis']:
                    day = r['analysis']['day']
                    html += f'''
                <div class="indicator-grid">
                    <div class="indicator">
                        <div class="indicator-label">日线MA</div>
                        <div class="indicator-value">5:{day['ma']['ma5']} 10:{day['ma']['ma10']} 20:{day['ma']['ma20']}</div>
                    </div>
                    <div class="indicator">
                        <div class="indicator-label">KDJ</div>
                        <div class="indicator-value">K:{day['kdj']['k']:.1f} D:{day['kdj']['d']:.1f} J:{day['kdj']['j']:.1f}</div>
                    </div>
                    <div class="indicator">
                        <div class="indicator-label">MACD</div>
                        <div class="indicator-value">DIF:{day['macd']['dif']:.3f} DEA:{day['macd']['dea']:.3f}</div>
                    </div>
                    <div class="indicator">
                        <div class="indicator-label">零轴状态</div>
                        <div class="indicator-value">零轴: {'上✅' if day['macd']['above_zero'] else '下❌'}</div>
                    </div>
                </div>
'''
                
                # 显示量价
                if 'volume_price' in r:
                    vp = r['volume_price']
                    vp_color = '#22c55e' if vp['match'] else '#f59e0b'
                    html += f'''
                <div style="margin-top:10px;padding:10px;background:rgba(255,255,255,0.03);border-radius:8px;font-size:0.85em;">
                    <span style="color:#a0a0a0;">量价:</span> {vp['pattern']} | 放量{vp['volume_ratio']}倍 | {'⚠️背离' if vp['背离'] else '正常'}
                </div>
'''
                
                # 显示信号标签
                if r['match_reasons']:
                    html += '<div class="signal">'
                    for reason in r['match_reasons'][:4]:
                        tag_class = 'green' if '✅' in reason else 'blue' if '📈' in reason or '🔥' in reason else 'orange'
                        html += f'<span class="signal-tag {tag_class}">{reason}</span>'
                    html += '</div>'
                
                html += '</div></div>'
        
        html += f'''
        <div style="text-align:center;padding:20px;color:#666;font-size:0.85em;">
            王炸选股系统 V2.0 | 报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>
'''
        return html


# ==================== 配置展示 ====================

def show_config_info():
    """显示完整配置信息"""
    print("\n" + "=" * 70)
    print("📋 王炸选股系统 V2.0 - 完整配置菜单")
    print("=" * 70)
    
    for name, config in AdvancedConfigManager.get_strategies().items():
        print(f"\n【{name}】{config['description']}")
        print("-" * 50)
        
        # 均线配置
        print("  📏 均线配置:")
        for period in ['day', 'week', 'month']:
            period_name = {'day': '日线', 'week': '周线', 'month': '月线'}[period]
            ma_cfg = config['ma'][period]
            items = [k for k, v in ma_cfg.items() if v]
            if items:
                print(f"     {period_name}: {', '.join(items)}")
        
        # KDJ配置
        print("  📊 KDJ配置:")
        kdj_cfg = config['kdj']
        if kdj_cfg['golden_cross_above_zero']:
            print("     ✅ 双金在零轴上")
        if kdj_cfg['dead_cross_below_zero']:
            print("     ✅ 双死在零轴下")
        if kdj_cfg['j_below_20']:
            print("     ✅ J值超卖(<20)")
        if kdj_cfg['j_above_80']:
            print("     ✅ J值超买(>80)")
        
        # MACD配置
        print("  📉 MACD配置:")
        macd_cfg = config['macd']
        if macd_cfg['above_zero']:
            print("     ✅ 在零轴之上")
        if macd_cfg['golden_cross']:
            print("     ✅ 金叉信号")
        
        # 量价配置
        print("  📦 量价配置:")
        vp_cfg = config['volume_price']
        if vp_cfg['enabled']:
            print(f"     模式: {', '.join(vp_cfg['patterns'])}")
            if vp_cfg.get('背离检测'):
                print("     ✅ 背离检测已开启")
        
        print()


# ==================== 主程序 ====================

def main():
    import sys
    
    screener = AdvancedScreener()
    
    # 默认股票池
    default_stocks = ['300763', '002459', '300827']
    
    # 解析参数
    strategy = '稳健型'
    stocks = default_stocks
    show_config = False
    realtime = False
    monitor_interval = 5
    
    i = 1
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg in ['--help', '-h']:
            show_config_info()
            print("\n【使用示例】")
            print("  python3 stock_screener_advanced.py                    # 默认稳健型分析")
            print("  python3 stock_screener_advanced.py 激进型           # 使用激进型策略")
            print("  python3 stock_screener_advanced.py --config         # 显示配置信息")
            print("  python3 stock_screener_advanced.py --realtime 300763 # 实时监测")
            print("  python3 stock_screener_advanced.py --html 激进型     # 生成HTML报告")
            return
        elif arg == '--config':
            show_config_info()
            return
        elif arg == '--realtime':
            realtime = True
            if i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith('-'):
                stocks = [sys.argv[i + 1]]
                i += 1
        elif arg == '--interval' and i + 1 < len(sys.argv):
            monitor_interval = int(sys.argv[i + 1])
            i += 1
        elif arg in AdvancedConfigManager.get_strategies():
            strategy = arg
        else:
            stocks.append(arg)
        i += 1
    
    if realtime:
        # 实时监测模式
        monitor = StockMonitor(stocks, AdvancedConfigManager.get_strategy(strategy), monitor_interval)
        monitor.start()
    else:
        # 分析模式
        print(f"\n📊 使用策略：{strategy}")
        print(f"📈 分析股票：{', '.join(stocks)}")
        print()
        
        results = screener.screen(stocks, strategy)
        
        # 生成文本报告
        print(ReportGenerator.generate_text(results, strategy))
        
        # 生成HTML报告
        html = ReportGenerator.generate_html(results, strategy)
        import os
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        os.makedirs(desktop, exist_ok=True)
        html_path = os.path.join(desktop, f'王炸选股报告_V2_{strategy}.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"\n📄 HTML报告已生成: {html_path}")


if __name__ == "__main__":
    main()
    
