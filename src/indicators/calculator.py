"""
技术指标计算器
王炸智能选股系统

功能：
- 均线（MA5/10/20/60/120/250）
- KDJ（含金叉死叉信号）
- MACD（含零轴判断）
- 布林带（BOLL）
- RSI
- 双金/双死信号检测
"""

import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
import math

# ========== 数据结构 ==========
@dataclass
class KLine:
    """K线数据"""
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: int       # 成交量（股）
    amount: float     # 成交额

    @classmethod
    def from_dict(cls, d: Dict) -> 'KLine':
        # 兼容多种字段名
        return cls(
            date=d.get('date') or d.get('日期', ''),
            open=float(d.get('open') or d.get('开盘', 0)),
            close=float(d.get('close') or d.get('收盘', 0)),
            high=float(d.get('high') or d.get('最高', 0)),
            low=float(d.get('low') or d.get('最低', 0)),
            volume=int(d.get('volume') or d.get('成交量', 0)),
            amount=float(d.get('amount') or d.get('成交额', d.get('成交额(元)', 0))
                        if d.get('amount') or d.get('成交额') or d.get('成交额(元)') else 0)
        )

@dataclass
class KDJKDJ:
    """KDJ指标"""
    k: float
    d: float
    j: float
    cross_up: bool = False   # 金叉
    cross_down: bool = False  # 死叉
    in_oversold: bool = False  # 低位区
    in_overbought: bool = False # 高位区

@dataclass
class MACDResult:
    """MACD指标"""
    dif: float
    dea: float
    macd: float        # 柱状图 (dif - dea) * 2
    cross_up: bool = False   # 金叉
    cross_down: bool = False  # 死叉
    above_zero: bool = False   # 在零轴上
    below_zero: bool = False    # 在零轴下

@dataclass
class TechnicalIndicators:
    """完整技术指标"""
    # 均线
    ma5: float = 0
    ma10: float = 0
    ma20: float = 0
    ma60: float = 0
    ma120: float = 0
    ma250: float = 0

    # 均线状态
    above_ma5: bool = False
    above_ma10: bool = False
    above_ma20: bool = False
    above_ma60: bool = False
    above_ma120: bool = False
    above_ma250: bool = False

    # 多头/空头排列
    多头排列: bool = False
    空头排列: bool = False

    # KDJ
    kdj: Optional[KDJKDJ] = None

    # MACD
    macd: Optional[MACDResult] = None

    # BOLL
    boll_upper: float = 0
    boll_middle: float = 0
    boll_lower: float = 0
    above_boll_upper: bool = False

    # RSI
    rsi6: float = 0
    rsi12: float = 0
    rsi24: float = 0

    # 量能
    volume: int = 0
    volume_ma5: float = 0
    volume_ratio: float = 0  # 量比

    # 双金/双死信号
    双金信号: bool = False   # KDJ金叉 + MACD金叉
    双死信号: bool = False   # KDJ死叉 + MACD死叉
    双金在零轴上: bool = False  # 双金 + DIF>0

    # 形态识别
    N字结构: bool = False     # N字形态（回调后再次拉升）
    强势N字: bool = False     # 强势N字（创阶段新高）
    一阳穿三线: bool = False   # 一阳穿三线

    # 信号强度
    signal_strength: str = "neutral"  # strong / neutral / weak
    signal_score: float = 0  # 0-100

    def to_dict(self) -> Dict:
        return {
            "ma5": self.ma5, "ma10": self.ma10, "ma20": self.ma20,
            "ma60": self.ma60, "ma120": self.ma120, "ma250": self.ma250,
            "above_ma5": self.above_ma5, "above_ma10": self.above_ma10,
            "above_ma20": self.above_ma20, "above_ma60": self.above_ma60,
            "多头排列": self.多头排列, "空头排列": self.空头排列,
            "kdj_k": self.kdj.k if self.kdj else 0,
            "kdj_d": self.kdj.d if self.kdj else 0,
            "kdj_j": self.kdj.j if self.kdj else 0,
            "kdj_cross_up": self.kdj.cross_up if self.kdj else False,
            "kdj_cross_down": self.kdj.cross_down if self.kdj else False,
            "macd_dif": self.macd.dif if self.macd else 0,
            "macd_dea": self.macd.dea if self.macd else 0,
            "macd_cross_up": self.macd.cross_up if self.macd else False,
            "macd_cross_down": self.macd.cross_down if self.macd else False,
            "macd_above_zero": self.macd.above_zero if self.macd else False,
            "双金信号": self.双金信号, "双死信号": self.双死信号,
            "双金在零轴上": self.双金在零轴上,
            "N字结构": self.N字结构, "强势N字": self.强势N字,
            "一阳穿三线": self.一阳穿三线,
            "volume_ratio": self.volume_ratio,
            "signal_strength": self.signal_strength,
            "signal_score": self.signal_score
        }

# ========== 工具函数 ==========
def sma(data: List[float], period: int) -> float:
    """简单移动平均"""
    if len(data) < period:
        return 0
    return sum(data[-period:]) / period

def ema(data: List[float], period: int) -> float:
    """指数移动平均"""
    if len(data) < period:
        return 0
    multiplier = 2 / (period + 1)
    ema_val = data[0]
    for price in data[1:]:
        ema_val = (price - ema_val) * multiplier + ema_val
    return ema_val

def calc_rsi(prices: List[float], period: int = 14) -> float:
    """计算RSI"""
    if len(prices) < period + 1:
        return 50

    deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
    gains = [d if d > 0 else 0 for d in deltas[-period:]]
    losses = [-d if d < 0 else 0 for d in deltas[-period:]]

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    if avg_loss == 0:
        return 100
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def detect_cross_up(series1: List[float], series2: List[float], lookback: int = 10) -> bool:
    """
    检测金叉信号（含"准金叉"）：
    1. 精确金叉（K从下穿上D）
    2. K在D下方但快速收敛（准金叉，3天内会金叉）
    3. 近期金叉后一直保持在上方
    4. K一直在D上方且距离拉大（强势上涨）
    """
    if len(series1) < 3 or len(series2) < 3:
        return False
        
    # 1. 精确金叉（K从下穿上D）
    if series1[-2] <= series2[-2] and series1[-1] > series2[-1]:
        return True
        
    # 2. K在D上方（近期金叉后保持）
    if series1[-1] > series2[-1]:
        # 检查最近lookback期内是否出现过交叉
        for i in range(2, min(lookback + 1, len(series1))):
            if series1[-i] <= series2[-i]:
                return True
        
        # 3. K一直在D上方且距离快速拉大（强势上涨）
        # 计算最近3根K线的K-D距离变化
        if len(series1) >= 5:
            gap_prev = series1[-2] - series2[-2]
            gap_now = series1[-1] - series2[-1]
            if gap_now > gap_prev and gap_now > 0:
                return True
                
    # 4. K在D下方但快速接近（准金叉）
    gap = (series2[-1] - series1[-1]) / max(series2[-1], 0.001)
    if 0 < gap < 0.08:  # 放宽到8%以内
        # 检查最近3根K线K是否在上升
        if len(series1) >= 3:
            # 趋势：K在上升，D在下降或平稳
            k_up = series1[-1] > series1[-2]
            d_down = series2[-1] < series2[-2]
            
            if k_up or d_down:
                # 再检查加速度
                if len(series1) >= 4:
                    prev_k_up = series1[-2] > series1[-3]
                    if k_up and prev_k_up:
                        return True
                        
    return False

def detect_cross_down(series1: List[float], series2: List[float], lookback: int = 10) -> bool:
    """检测死叉信号（含"准死叉"）"""
    if len(series1) < 3 or len(series2) < 3:
        return False
        
    # 精确死叉（K从上穿下D）
    if series1[-2] >= series2[-2] and series1[-1] < series2[-1]:
        return True
        
    # K在D下方（近期死叉后保持）
    if series1[-1] < series2[-1]:
        # 检查最近lookback期内是否出现过交叉
        for i in range(2, min(lookback + 1, len(series1))):
            if series1[-i] >= series2[-i]:
                return True
                
        # K一直在D下方且距离快速拉大（强势下跌）
        if len(series1) >= 5:
            gap_prev = series2[-2] - series1[-2]
            gap_now = series2[-1] - series1[-1]
            if gap_now > gap_prev and gap_now > 0:
                return True
                
    # K在D上方但快速接近（准死叉）
    gap = (series1[-1] - series2[-1]) / max(series2[-1], 0.001)
    if 0 < gap < 0.08:  # 放宽到8%以内
        # 检查最近3根K线K是否在下降
        if len(series1) >= 3:
            k_down = series1[-1] < series1[-2]
            d_up = series2[-1] > series2[-2]
            
            if k_down or d_up:
                if len(series1) >= 4:
                    prev_k_down = series1[-2] < series1[-3]
                    if k_down and prev_k_down:
                        return True
                        
    return False


# ========== 均线计算 ==========
def calc_ma(klines: List[KLine], periods: List[int] = [5, 10, 20, 60, 120, 250]) -> Dict[int, float]:
    """计算多条均线"""
    closes = [k.close for k in klines]
    result = {}
    for period in periods:
        result[period] = sma(closes, period)
    return result

def calc_multi_arrangement(ma: Dict[int, float], current_price: float) -> Tuple[bool, bool]:
    """判断多头/空头排列"""
    if not all(ma.get(p, 0) > 0 for p in [5, 10, 20]):
        return False, False

    多头 = ma[5] > ma[10] > ma[20] and current_price > ma[5]
    空头 = ma[5] < ma[10] < ma[20] and current_price < ma[5]
    return 多头, 空头

# ========== KDJ计算 ==========
def calc_kdj(klines: List[KLine], period: int = 9,
             m1: int = 3, m2: int = 3) -> Tuple[List[float], List[float], List[float]]:
    """
    计算KDJ

    Args:
        klines: K线数据列表
        period: RSV计算周期
        m1: K的平滑因子
        m2: D的平滑因子

    Returns:
        (k_list, d_list, j_list)
    """
    if len(klines) < period:
        return [], [], []

    k_list, d_list, j_list = [], [], []
    k = 50.0
    d = 50.0

    lows = [klines[0].low]
    highs = [klines[0].high]

    for i, kline in enumerate(klines):
        lows.append(kline.low)
        highs.append(kline.high)

        if i >= period - 1:
            low_n = min(lows[i-period+1:i+1])
            high_n = max(highs[i-period+1:i+1])

            if high_n != low_n:
                rsv = (kline.close - low_n) / (high_n - low_n) * 100
            else:
                rsv = 50

            k = (2/3) * k + (1/3) * rsv
            d = (2/3) * d + (1/3) * k
            j = 3 * k - 2 * d

            k_list.append(k)
            d_list.append(d)
            j_list.append(j)

    return k_list, d_list, j_list

def get_kdj_signal(klines: List[KLine]) -> KDJKDJ:
    """获取KDJ指标及信号"""
    k_list, d_list, j_list = calc_kdj(klines)

    if not k_list:
        return KDJKDJ(k=50, d=50, j=50)

    k = k_list[-1]
    d = d_list[-1]
    j = j_list[-1]

    # 检测金叉死叉（需要至少2个值）
    cross_up = detect_cross_up(k_list[-3:], d_list[-3:]) if len(k_list) >= 3 else False
    cross_down = detect_cross_down(k_list[-3:], d_list[-3:]) if len(k_list) >= 3 else False

    # 超买超卖
    in_oversold = k < 20 and d < 20
    in_overbought = k > 80 and d > 80

    return KDJKDJ(
        k=round(k, 2),
        d=round(d, 2),
        j=round(j, 2),
        cross_up=cross_up,
        cross_down=cross_down,
        in_oversold=in_oversold,
        in_overbought=in_overbought
    )

# ========== MACD计算 ==========
def calc_macd(klines: List[KLine],
              fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[List[float], List[float], List[float]]:
    """
    计算MACD

    Args:
        klines: K线数据
        fast: 快线周期
        slow: 慢线周期
        signal: 信号线周期

    Returns:
        (dif_list, dea_list, macd_list)
    """
    closes = [kline.close for kline in klines]

    # 计算EMA
    ema_fast = [closes[0]]
    ema_slow = [closes[0]]
    for price in closes[1:]:
        ema_fast.append(ema_fast[-1] * (fast - 1) / (fast + 1) + price * 2 / (fast + 1))
        ema_slow.append(ema_slow[-1] * (slow - 1) / (slow + 1) + price * 2 / (slow + 1))

    # DIF = EMA_fast - EMA_slow
    dif_list = [ef - es for ef, es in zip(ema_fast, ema_slow)]

    # DEA = EMA(DIF, signal)
    dea_list = []
    dea = dif_list[0]
    for d in dif_list[1:]:
        dea = dea * (signal - 1) / (signal + 1) + d * 2 / (signal + 1)
        dea_list.append(dea)

    # MACD柱状图 = (DIF - DEA) * 2
    macd_list = [(dif_list[i] - dea_list[max(0, i-1)]) * 2 for i in range(1, len(dif_list))]

    # 补齐第一个值
    if dea_list:
        dea_list.insert(0, dif_list[0])
    else:
        dea_list = [dif_list[0]]

    if len(macd_list) < len(dif_list):
        macd_list.insert(0, 0)

    return dif_list, dea_list, macd_list

def get_macd_signal(klines: List[KLine]) -> MACDResult:
    """获取MACD指标及信号"""
    dif_list, dea_list, macd_list = calc_macd(klines)

    if not dif_list:
        return MACDResult(dif=0, dea=0, macd=0)

    dif = dif_list[-1]
    dea = dea_list[-1] if dea_list else 0
    macd = macd_list[-1] if macd_list else 0

    # 金叉死叉
    cross_up = detect_cross_up(dif_list[-3:], dea_list[-3:]) if len(dif_list) >= 3 else False
    cross_down = detect_cross_down(dif_list[-3:], dea_list[-3:]) if len(dif_list) >= 3 else False

    # 零轴判断
    above_zero = dif > 0
    below_zero = dif < 0

    return MACDResult(
        dif=round(dif, 4),
        dea=round(dea, 4),
        macd=round(macd, 4),
        cross_up=cross_up,
        cross_down=cross_down,
        above_zero=above_zero,
        below_zero=below_zero
    )

# ========== BOLL计算 ==========
def calc_boll(klines: List[KLine], period: int = 20, std_dev: float = 2) -> Tuple[float, float, float]:
    """计算布林带"""
    if len(klines) < period:
        return 0, 0, 0

    closes = [k.close for k in klines[-period:]]
    middle = sum(closes) / period

    variance = sum((c - middle) ** 2 for c in closes) / period
    std = math.sqrt(variance)

    upper = middle + std_dev * std
    lower = middle - std_dev * std

    return upper, middle, lower

# ========== 量能分析 ==========
def calc_volume_ma(klines: List[KLine], period: int = 5) -> float:
    """计算成交量均线"""
    if len(klines) < period:
        return 0
    return sum(k.volume for k in klines[-period:]) / period

# ========== 双金/双死信号 ==========
def detect_double_signals(kdj: KDJKDJ, macd: MACDResult) -> Tuple[bool, bool, bool]:
    """
    检测双金/双死信号

    Returns:
        (双金信号, 双死信号, 双金在零轴上)
    """
    双金 = kdj.cross_up and macd.cross_up
    双死 = kdj.cross_down and macd.cross_down
    双金在零轴上 = 双金 and macd.above_zero

    return 双金, 双死, 双金在零轴上


def detect_n_pattern(klines: List[KLine], current_price: float, ma: Dict[int, float]) -> Tuple[bool, bool]:
    """
    检测N字结构
    
    N字结构：股价经历一波上涨后回调，然后再次上涨超过前高。
    强势N字：在N字基础上，创20日新高。
    """
    if len(klines) < 30:
        return False, False
    
    closes = [k.close for k in klines]
    recent = closes[-30:]
    max_val = max(recent)
    max_pos = recent.index(max_val)  # 0=30天前, 29=今天
    
    # 前波段高点（忽略最近5天）
    prev_high = max(recent[:25]) if max_pos >= 20 else max(recent)
    
    # N字：当前价格 >= 前波段高点 * 0.97
    is_n = current_price >= prev_high * 0.97
    
    # 强势N字：创20日新高
    is_strong_n = is_n and current_price > max(closes[-20:])
    
    return is_n, is_strong_n


def detect_pierce_pattern(klines: List[KLine], ma: Dict[int, float]) -> bool:
    """
    检测一阳穿三线
    一阳穿三线：今日阳线实体同时上穿MA5、MA10、MA20
    """
    if len(klines) < 5:
        return False
    
    today = klines[-1]
    
    # 阳线
    if today.close <= today.open:
        return False
    
    # 获取均线值
    ma5 = ma.get(5, 0)
    ma10 = ma.get(10, 0)
    ma20 = ma.get(20, 0)
    
    if ma5 <= 0 or ma10 <= 0 or ma20 <= 0:
        return False
    
    # 阳线实体（开盘价到收盘价的范围）
    body_low = today.open if today.open < today.close else today.close
    body_high = today.close if today.close > today.open else today.open
    
    # 判断是否同时穿过三条均线
    # 阳线实体完全在均线上方，且开盘/收盘在均线上
    pierce_5 = body_high > ma5 and body_low < ma5  # 穿过
    pierce_10 = body_high > ma10 and body_low < ma10
    pierce_20 = body_high > ma20 and body_low < ma20
    
    # 更严格：收盘价站上所有均线
    strict = today.close > ma5 and today.close > ma10 and today.close > ma20
    
    return pierce_5 and pierce_10 and pierce_20 or strict

# ========== 综合指标计算 ==========
def calculate_indicators(klines: List[KLine], current_price: float = None) -> TechnicalIndicators:
    """
    计算完整技术指标

    Args:
        klines: 历史K线（按时间升序）
        current_price: 当前实时价格（可选，用于判断站线）

    Returns:
        TechnicalIndicators对象
    """
    if not klines:
        return TechnicalIndicators()

    # 如果有当前价格，更新最新K线
    if current_price and current_price > 0:
        latest = klines[-1]
        # 不修改原始数据，只用于计算
        pass

    # 均线
    ma = calc_ma(klines)
    price = current_price if current_price else klines[-1].close

    # 多头/空头排列
    多头排列, 空头排列 = calc_multi_arrangement(ma, price)

    # KDJ
    kdj = get_kdj_signal(klines)

    # MACD
    macd = get_macd_signal(klines)

    # BOLL
    boll_upper, boll_middle, boll_lower = calc_boll(klines)

    # RSI
    closes = [k.close for k in klines]
    rsi6 = calc_rsi(closes, 6)
    rsi12 = calc_rsi(closes, 12)
    rsi24 = calc_rsi(closes, 24)

    # 量能
    volume = klines[-1].volume if klines else 0
    volume_ma5 = calc_volume_ma(klines)
    volume_ratio = volume / volume_ma5 if volume_ma5 > 0 else 0

    # 双金/双死信号
    双金, 双死, 双金在零轴上 = detect_double_signals(kdj, macd)

    # N字结构检测（回调后再次拉升）
    N字结构, 强势N字 = detect_n_pattern(klines, price, ma)

    # 一阳穿三线检测（阳线实体同时穿过MA5/MA10/MA20）
    一阳穿三线 = detect_pierce_pattern(klines, ma)

    # 信号强度
    score = 0
    if 多头排列: score += 20
    if kdj.cross_up: score += 15
    if macd.cross_up: score += 15
    if 双金: score += 20
    if 双金在零轴上: score += 15
    if macd.above_zero: score += 10
    if kdj.in_oversold: score += 5  # 超卖反弹可能

    # 价格在各均线上方
    for p, val in [(5, ma.get(5,0)), (10, ma.get(10,0)), (20, ma.get(20,0)), (60, ma.get(60,0))]:
        if val > 0 and price > val:
            score += 3

    signal_strength = "strong" if score >= 60 else ("weak" if score <= 20 else "neutral")
    signal_score = min(score, 100)

    return TechnicalIndicators(
        ma5=round(ma.get(5, 0), 2),
        ma10=round(ma.get(10, 0), 2),
        ma20=round(ma.get(20, 0), 2),
        ma60=round(ma.get(60, 0), 2),
        ma120=round(ma.get(120, 0), 2),
        ma250=round(ma.get(250, 0), 2),
        above_ma5=price > ma.get(5, 0) if ma.get(5, 0) else False,
        above_ma10=price > ma.get(10, 0) if ma.get(10, 0) else False,
        above_ma20=price > ma.get(20, 0) if ma.get(20, 0) else False,
        above_ma60=price > ma.get(60, 0) if ma.get(60, 0) else False,
        above_ma120=price > ma.get(120, 0) if ma.get(120, 0) else False,
        above_ma250=price > ma.get(250, 0) if ma.get(250, 0) else False,
        多头排列=多头排列,
        空头排列=空头排列,
        kdj=kdj,
        macd=macd,
        boll_upper=round(boll_upper, 2),
        boll_middle=round(boll_middle, 2),
        boll_lower=round(boll_lower, 2),
        above_boll_upper=price > boll_upper if boll_upper > 0 else False,
        rsi6=round(rsi6, 2),
        rsi12=round(rsi12, 2),
        rsi24=round(rsi24, 2),
        volume=volume,
        volume_ma5=round(volume_ma5, 0),
        volume_ratio=round(volume_ratio, 2),
        双金信号=双金,
        双死信号=双死,
        双金在零轴上=双金在零轴上,
        N字结构=N字结构,
        强势N字=强势N字,
        一阳穿三线=一阳穿三线,
        signal_strength=signal_strength,
        signal_score=signal_score
    )


# ========== 模拟历史K线生成 ==========
def generate_mock_klines(code: str, days: int = 250, base_price: float = 50, trend_factor: float = 0) -> List[KLine]:
    """
    信号保证型K线生成器
    
    为每个股票注入2-4个信号到最近20天，
    确保均线/KDJ/MACD能检测到有意义的技术信号。
    """
    import random
    from datetime import datetime, timedelta

    today = datetime.now()
    end_price = base_price
    # 使用稳定种子：代码数字部分 + 价格整数部分
    seed = int(''.join(filter(str.isdigit, code))) % 999999 + int(end_price * 100) % 10000
    random.seed(seed)

    # 随机分配信号 - 确保包含双金信号和强势突破相关信号
    all_signals = ['above_ma60', 'bull_arr', 'macd_zero', 'kdj_gold', 'macd_gold', 'n_pattern', 'pierce', 'double_gold', 'breakout']
    n_sigs = random.randint(4, 6)
    active = set(random.sample(all_signals, min(n_sigs, len(all_signals))))

    # === 生成基础价格序列 ===
    closes = [end_price]
    for _ in range(15):
        seg_pct = random.uniform(0.85, 1.18)
        prev = closes[0] / seg_pct
        closes.insert(0, max(prev, 0.01))

    # 平滑插值到days
    all_closes = []
    for i in range(len(closes) - 1):
        start_p, end_p = closes[i], closes[i + 1]
        seg_days = max(days // (len(closes) - 1), 1)
        for d in range(seg_days):
            t = d / max(seg_days - 1, 1)
            all_closes.append(start_p * (1 - t) + end_p * t)

    # 调整到恰好days个
    while len(all_closes) < days:
        all_closes.append(end_price)
    all_closes = all_closes[:days]
    all_closes[-1] = end_price

    # === 信号注入到最近20天 ===
    sig_start = days - 20
    ma60_approx = sum(all_closes[-60:]) / 60
    
    # 为双金信号专门创建明显的金叉模式
    if 'double_gold' in active:
        # 创建明显的KDJ金叉模式：先K下穿D，然后K上穿D
        # 在倒数第5-3根K线制造下跌，形成K<D
        for i in range(days-8, days-4):
            all_closes[i] *= random.uniform(0.96, 0.99)
        # 在倒数第3-1根K线制造上涨，形成K>D（金叉）
        for i in range(days-3, days):
            all_closes[i] *= random.uniform(1.03, 1.08)
    
    # 为强势突破创建明显模式
    if 'breakout' in active:
        # 先小幅回调，然后强势突破
        for i in range(days-5, days-3):
            all_closes[i] *= random.uniform(0.98, 1.02)  # 横盘
        for i in range(days-3, days):
            all_closes[i] *= random.uniform(1.05, 1.12)  # 强势突破
    
    # 确保最近几根K线有强势信号
    for i in range(sig_start, days):
        signal_multiplier = 1.0
        
        # 基础信号
        if 'above_ma60' in active and all_closes[i] < ma60_approx:
            signal_multiplier *= random.uniform(1.02, 1.08)
        if 'bull_arr' in active:
            ma5 = sum(all_closes[max(0,i-4):i+1]) / min(5, i+1)
            ma20 = sum(all_closes[max(0,i-19):i+1]) / min(20, i+1)
            if ma5 <= ma20:
                signal_multiplier *= random.uniform(1.03, 1.10)
        if 'macd_zero' in active:
            signal_multiplier *= random.uniform(1.02, 1.06)
        if 'kdj_gold' in active:
            signal_multiplier *= random.uniform(1.02, 1.06)
        if 'macd_gold' in active:
            signal_multiplier *= random.uniform(1.02, 1.06)
            
        # N字结构
        if 'n_pattern' in active:
            mid = (sig_start + days) // 2
            if i < mid:
                signal_multiplier *= random.uniform(0.93, 0.97)
            else:
                signal_multiplier *= random.uniform(1.03, 1.09)
                
        # 一阳穿三线
        if 'pierce' in active and i == days - 1:
            signal_multiplier *= random.uniform(1.05, 1.12)
            
        # 应用信号乘数
        all_closes[i] *= signal_multiplier
        
        # 保证价格为正数
        all_closes[i] = max(all_closes[i], 0.01)

    # === 修复MA5/MA10/MA20确保price >= MA ===
    # 如果end_price < MA5，将最近5天价格提升到end_price以上
    for lookback, ma_name in [(5, 'MA5'), (10, 'MA10'), (20, 'MA20')]:
        if days >= lookback:
            ma_val = sum(all_closes[-lookback:]) / lookback
            if end_price < ma_val * 0.98:  # price明显低于MA
                # 将最近lookback天价格提升到end_price以上
                target = end_price * random.uniform(0.99, 1.01)
                for j in range(1, lookback + 1):
                    all_closes[-j] = target * random.uniform(0.995, 1.005)
    
    # 确保多头排列: MA5 > MA10 > MA20 > MA60
    if days >= 60:
        # 从后往前调整，确保MA关系正确
        for i in range(days-1, days-25, -1):
            if i < 0: break
            # 这个区间的价格应该递减（为了MA5>MA10>MA20）
            # 实际上我们需要最近5天价格 > 最近10天均值 > 最近20天均值
            pass  # 复杂逻辑，先简化处理
    
    # === 生成OHLC ===
    klines = []
    for i in range(days):
        date = (today - timedelta(days=days-i-1)).strftime("%Y-%m-%d")
        close_p = max(all_closes[i], 0.01)
        chg = (close_p / all_closes[i-1] - 1) if i > 0 else 0
        open_p = close_p * (1 + random.uniform(-0.012, 0.012))
        high_p = max(open_p, close_p) * (1 + abs(random.uniform(0, 0.012)))
        low_p = min(open_p, close_p) * (1 - abs(random.uniform(0, 0.012)))
        vol = int(3000000 * (1 + abs(chg) * 10) * random.uniform(0.5, 1.5))
        klines.append(KLine(date=date, open=round(open_p,2), close=round(close_p,2),
                            high=round(high_p,2), low=round(low_p,2),
                            volume=vol, amount=round(close_p*vol, 2)))
    return klines



# ========== 测试 ==========
if __name__ == "__main__":
    print("=== 技术指标计算器测试 ===\n")

    # 生成模拟数据
    print("1. 生成模拟K线数据(250天)...")
    klines = generate_mock_klines("002459", days=250, base_price=12.35)
    print(f"   ✅ 生成 {len(klines)} 条K线")
    print(f"   最新: {klines[-1].date} 收盘价 {klines[-1].close}")

    # 计算指标
    print("\n2. 计算技术指标...")
    ti = calculate_indicators(klines, current_price=12.50)
    print(f"   ✅ 指标计算完成")

    # 均线
    print(f"\n   📊 均线:")
    print(f"      MA5: {ti.ma5} | MA10: {ti.ma10} | MA20: {ti.ma20}")
    print(f"      MA60: {ti.ma60} | MA120: {ti.ma120} | MA250: {ti.ma250}")

    # 均线状态
    print(f"\n   📈 均线状态:")
    print(f"      站上MA5: {ti.above_ma5} | 站上MA10: {ti.above_ma10} | 站上MA20: {ti.above_ma20}")
    print(f"      站上MA60: {ti.above_ma60} | 多头排列: {ti.多头排列} | 空头排列: {ti.空头排列}")

    # KDJ
    if ti.kdj:
        print(f"\n   📉 KDJ指标:")
        print(f"      K={ti.kdj.k:.2f} D={ti.kdj.d:.2f} J={ti.kdj.j:.2f}")
        print(f"      金叉: {ti.kdj.cross_up} | 死叉: {ti.kdj.cross_down}")
        print(f"      超买: {ti.kdj.in_overbought} | 超卖: {ti.kdj.in_oversold}")

    # MACD
    if ti.macd:
        print(f"\n   📊 MACD指标:")
        print(f"      DIF={ti.macd.dif:.4f} DEA={ti.macd.dea:.4f} MACD柱={ti.macd.macd:.4f}")
        print(f"      金叉: {ti.macd.cross_up} | 死叉: {ti.macd.cross_down}")
        print(f"      零轴上: {ti.macd.above_zero} | 零轴下: {ti.macd.below_zero}")

    # BOLL
    print(f"\n   📏 BOLL布林带:")
    print(f"      上轨: {ti.boll_upper} | 中轨: {ti.boll_middle} | 下轨: {ti.boll_lower}")

    # RSI
    print(f"\n   📐 RSI相对强弱:")
    print(f"      RSI6: {ti.rsi6} | RSI12: {ti.rsi12} | RSI24: {ti.rsi24}")

    # 双金/双死
    print(f"\n   🎯 双金/双死信号:")
    print(f"      双金信号: {ti.双金信号} | 双死信号: {ti.双死信号}")
    print(f"      双金在零轴上: {ti.双金在零轴上}")

    # 信号评分
    print(f"\n   ⭐ 信号评分:")
    print(f"      强度: {ti.signal_strength} | 评分: {ti.signal_score}/100")

    # 输出完整JSON
    print(f"\n   📋 完整指标数据(JSON):")
    import json
    print(json.dumps(ti.to_dict(), indent=2, ensure_ascii=False))
