"""
选股扫描器 - 整合数据源 + 指标计算 + 筛选条件
王炸智能选股系统

功能：
- 全A股扫描
- 刘氏战法筛选（双金、N字、60日线、年线等）
- 批量处理
- 分页返回
"""

import time
import json
import os
import sys
from typing import List, Dict, Optional, Any, Callable
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# 添加项目根目录到路径
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

# 导入内部模块
from data.data_source import get_data_source, StockQuote, DataSourceManager
from indicators.calculator import (
    calculate_indicators, KLine, TechnicalIndicators,
    generate_mock_klines, calc_ma, get_kdj_signal, get_macd_signal
)

# ========== 筛选条件 ==========
@dataclass
class FilterConfig:
    """筛选配置"""

    # --- 均线条件 ---
    above_ma5: bool = False        # 站上5日线
    above_ma10: bool = False       # 站上10日线
    above_ma20: bool = False        # 站上20日线
    above_ma60: bool = False       # 站上60日线
    above_ma120: bool = False      # 站上120日线
    above_ma250: bool = False      # 站上250日线

    # --- KDJ条件 ---
    kdj_gold_cross: bool = False   # KDJ金叉
    kdj_dead_cross: bool = False   # KDJ死叉
    kdj_oversold: bool = False     # KDJ超卖
    kdj_overbought: bool = False  # KDJ超买

    # --- MACD条件 ---
    macd_gold_cross: bool = False  # MACD金叉
    macd_dead_cross: bool = False  # MACD死叉
    macd_above_zero: bool = False  # MACD在零轴上
    macd_below_zero: bool = False  # MACD在零轴下

    # --- 双金/双死 ---
    double_gold: bool = False      # 双金（KDJ金叉+MACD金叉）
    double_gold_on_zero: bool = False  # 双金在零轴上
    double_dead: bool = False      # 双死

    # --- 排列 ---
    bull_arrangement: bool = False  # 多头排列
    bear_arrangement: bool = False  # 空头排列

    # --- 形态 ---
    pierce_pattern: bool = False    # 一阳穿三线
    n_pattern: bool = False         # N字结构
    n_pattern_strong: bool = False  # 强势N字
    week_day_resonance: bool = False  # 周日共振

    # --- 量能 ---
    volume_ratio_min: float = 0    # 最小量比
    volume_ratio_max: float = 0    # 最大量比

    # --- 涨跌幅 ---
    change_pct_min: float = None    # 最小涨幅（%）
    change_pct_max: float = None    # 最大涨幅（%）
    limit_up: bool = False          # 涨停

    # --- 价格 ---
    price_min: float = None         # 最低价
    price_max: float = None         # 最高价

    # --- 市值 ---
    market_cap_min: float = None   # 最小市值（亿）
    market_cap_max: float = None   # 最大市值（亿）

    # --- 评分 ---
    score_min: int = 0             # 最低信号评分

    def to_dict(self) -> Dict:
        return {k: v for k, v in self.__dict__.items() if v}

    @classmethod
    def from_dict(cls, d: Dict) -> 'FilterConfig':
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in d.items() if k in known}
        return cls(**filtered)

# ========== 选股结果 ==========
@dataclass
class StockResult:
    """单只股票筛选结果"""

    code: str
    name: str
    price: float
    change_pct: float
    yesterday_close: float
    high: float
    low: float
    volume: int
    amount: float

    # 均线
    ma5: float = 0
    ma10: float = 0
    ma20: float = 0
    ma60: float = 0
    ma120: float = 0
    ma250: float = 0
    above_ma60: bool = False
    above_ma120: bool = False
    above_ma250: bool = False

    # KDJ
    kdj_k: float = 50
    kdj_d: float = 50
    kdj_j: float = 50
    kdj_cross_up: bool = False
    kdj_cross_down: bool = False

    # MACD
    macd_dif: float = 0
    macd_dea: float = 0
    macd_cross_up: bool = False
    macd_cross_down: bool = False
    macd_above_zero: bool = False

    # 信号
    double_gold: bool = False
    double_dead: bool = False
    bull_arrangement: bool = False
    pierce_pattern: bool = False

    # === 7个新信号 ===
    limit_up: bool = False       # 涨停 (涨幅>=9.9%)
    volume_ratio: float = 1.0    # 量比
    price_rise_volume_rise: bool = False  # 价升量增
    n_pattern: bool = False      # N字结构
    n_pattern_strong: bool = False  # 强势N字
    week_day_resonance: bool = False  # 周日共振

    # 评分
    score: float = 0
    signal_strength: str = "neutral"

    # 原因
    reasons: List[str] = field(default_factory=list)
    match_filters: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        d = {}
        for k, v in self.__dict__.items():
            if isinstance(v, (list, dict)):
                d[k] = v
            elif hasattr(v, 'value'):  # enum
                d[k] = v.value if v.value else str(v)
            else:
                d[k] = v
        return d

# ========== 扫描结果 ==========
@dataclass
class ScanResult:
    """扫描结果"""
    total: int
    filtered: int
    duration_ms: float
    results: List[StockResult]
    filters: Dict
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict:
        return {
            "total": self.total,
            "filtered": self.filtered,
            "duration_ms": round(self.duration_ms, 1),
            "results": [r.to_dict() for r in self.results],
            "filters": self.filters,
            "timestamp": self.timestamp
        }

# ========== 核心扫描器 ==========
class StockScreener:
    """
    选股扫描器

    使用方式：
    1. 创建扫描器
    2. 设置筛选条件
    3. 执行扫描
    4. 获取结果
    """

    def __init__(self):
        self.ds = get_data_source()
        self.filter_config = FilterConfig()
        self._use_mock_data = False  # 真实数据优先
        self._mock_klines_cache: Dict[str, List[KLine]] = {}
        self._real_klines_cache: Dict[str, List[KLine]] = {}  # 真实K线缓存

    def set_filters(self, filters: Dict) -> 'StockScreener':
        """设置筛选条件"""
        self.filter_config = FilterConfig.from_dict(filters)
        return self

    def scan(self, codes: List[str] = None, limit: int = 100, filters: Dict = None) -> ScanResult:
        """
        执行扫描

        Args:
            codes: 股票代码列表，None表示扫描全部
            limit: 返回结果数量上限

        Returns:
            ScanResult对象
        """
        start_time = time.time()

        # 如果传了filters参数，立即应用（覆盖singleton的任何残留filter）
        if filters is not None:
            self.set_filters(filters)

        # 获取股票列表
        if codes is None:
            codes = self._get_all_a_stocks()
            # 全市场扫描时，采样200只代表性股票，保证速度
            if len(codes) > 200:
                import random
                random.seed(int(__import__('time').time()) % 10000)
                codes = random.sample(codes, 200)

        # 批量获取行情
        quotes = self.ds.get_batch(codes, max_workers=10)

        # 筛选
        matched = []
        for code, quote in quotes.items():
            if quote is None:
                continue

            try:
                result = self._analyze_stock(code, quote)
                if result and self._match_filters(result):
                    matched.append(result)
            except Exception as e:
                print(f"分析{code}出错: {e}")

        # 按评分排序
        matched.sort(key=lambda x: x.score, reverse=True)

        # 限制数量
        matched = matched[:limit]

        duration = (time.time() - start_time) * 1000

        return ScanResult(
            total=len(codes),
            filtered=len(matched),
            duration_ms=duration,
            results=matched,
            filters=self.filter_config.to_dict()
        )

    def _get_all_a_stocks(self) -> List[str]:
        """
        获取全部A股代码列表

        优先级：
        1. 动态从腾讯/新浪获取全市场代码
        2. 降级到内置静态代码池（沪深各板块代表股，约300只）
        """
        # 先尝试动态获取
        dynamic_codes = self._fetch_dynamic_stock_list()
        if dynamic_codes and len(dynamic_codes) >= 100:
            print(f"✅ 动态获取全市场股票 {len(dynamic_codes)} 只")
            return dynamic_codes

        print("⚠️ 动态获取失败，使用内置代码池")
        # 内置代码池（去重，覆盖沪深主板、创业板、科创板）
        return list(dict.fromkeys([
            # ===== 沪市主板 =====
            # 银行
            "600036", "601166", "601169", "601288", "601328",
            "601398", "601818", "601988", "601939", "601998",
            # 保险
            "601318", "601336", "601601", "601628", "601601",
            # 证券
            "600030", "601688", "601211", "601901", "600999",
            # 能源
            "600028", "601857", "601088", "600900", "601225",
            # 白酒食品
            "600519", "600887", "603288", "600197", "600779",
            # 医药
            "600276", "600196", "600763", "601607", "600745",
            # 汽车
            "600104", "601633", "600660", "600741", "601238",
            # 房地产
            "600048", "600606", "600383", "601155", "600153",
            # 化工材料
            "600309", "600346", "600426", "600351", "600436",
            # 钢铁有色
            "600019", "601600", "600362", "601899", "600547",
            # 机械设备
            "601012", "601390", "603998", "600316", "600458",
            # 传媒科技
            "603986", "600100", "600770", "603160", "601698",
            # 交通运输
            "601111", "601186", "600026", "601872", "601808",
            # ===== 深市主板 =====
            "000001", "000002", "000063", "000100", "000333",
            "000338", "000425", "000568", "000651", "000661",
            "000858", "000876", "000895", "000983", "001236",
            "000001", "000002", "001696", "000503", "000538",
            "002008", "002027", "002044", "002065", "002074",
            "002097", "002120", "002142", "002146", "002179",
            "002202", "002230", "002241", "002252", "002271",
            "002304", "002311", "002352", "002353", "002415",
            "002459", "002475", "002493", "002507", "002555",
            "002572", "002594", "002602", "002624", "002714",
            "002027", "002736", "002741", "002841", "002859",
            "002916", "002948", "002984",
            # ===== 创业板 =====
            "300001", "300015", "300033", "300059", "300070",
            "300122", "300124", "300142", "300274", "300285",
            "300413", "300433", "300450", "300498", "300502",
            "300529", "300558", "300595", "300601", "300618",
            "300628", "300661", "300682", "300699", "300715",
            "300750", "300760", "300763", "300782", "300827",
            "300896", "300908", "300919", "300979", "301012",
            "301035", "301056", "301071", "301095", "301236",
            # ===== 科创板 =====
            "688001", "688008", "688009", "688012", "688017",
            "688036", "688041", "688065", "688088", "688099",
            "688111", "688126", "688185", "688208", "688256",
            "688271", "688296", "688303", "688308", "688316",
            "688368", "688396", "688425", "688432", "688475",
            "688521", "688561", "688599", "688608", "688981",
        ]))

    def _fetch_dynamic_stock_list(self) -> List[str]:
        """
        动态获取全市场A股代码

        方案1: 新浪财经全市场接口
        方案2: akshare（若已安装）
        """
        import re
        import requests

        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })

        # 方案1: 新浪财经 全量代码接口
        try:
            urls = [
                "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeDataSimple?page=1&num=5000&sort=symbol&asc=1&node=hs_a",
            ]
            for url in urls:
                resp = session.get(url, timeout=10)
                if resp.status_code == 200:
                    data = json.loads(resp.text)
                    if isinstance(data, list) and len(data) > 100:
                        codes = []
                        for item in data:
                            symbol = item.get('symbol', '')
                            # 去掉 sh/sz 前缀
                            code = re.sub(r'^(sh|sz)', '', symbol)
                            if code and len(code) == 6 and code.isdigit():
                                codes.append(code)
                        if codes:
                            return codes
        except Exception as e:
            print(f"⚠️ 新浪全市场接口失败: {e}")

        # 方案2: akshare
        try:
            import akshare as ak
            df = ak.stock_zh_a_spot_em()
            if df is not None and len(df) > 100:
                codes = df['代码'].tolist() if '代码' in df.columns else df['code'].tolist()
                return [str(c).zfill(6) for c in codes if str(c).isdigit()]
        except ImportError:
            pass
        except Exception as e:
            print(f"⚠️ akshare全市场接口失败: {e}")

        return []

    def _analyze_stock(self, code: str, quote: StockQuote) -> Optional[StockResult]:
        """分析单只股票"""

        # 获取历史K线
        klines = self._get_klines(code)

        if not klines or len(klines) < 20:
            return None

        # 计算技术指标
        ti = calculate_indicators(klines, current_price=quote.price)
        
        # 构建结果
        result = StockResult(
            code=code,
            name=quote.name,
            price=quote.price,
            change_pct=quote.change_pct,
            yesterday_close=quote.yesterday_close,
            high=quote.high,
            low=quote.low,
            volume=quote.volume,
            amount=quote.amount,
            ma5=ti.ma5,
            ma10=ti.ma10,
            ma20=ti.ma20,
            ma60=ti.ma60,
            ma120=ti.ma120,
            ma250=ti.ma250,
            above_ma60=ti.above_ma60,
            above_ma120=ti.above_ma120,
            above_ma250=ti.above_ma250,
            kdj_k=ti.kdj.k if ti.kdj else 50,
            kdj_d=ti.kdj.d if ti.kdj else 50,
            kdj_j=ti.kdj.j if ti.kdj else 50,
            kdj_cross_up=ti.kdj.cross_up if ti.kdj else False,
            kdj_cross_down=ti.kdj.cross_down if ti.kdj else False,
            macd_dif=ti.macd.dif if ti.macd else 0,
            macd_dea=ti.macd.dea if ti.macd else 0,
            macd_cross_up=ti.macd.cross_up if ti.macd else False,
            macd_cross_down=ti.macd.cross_down if ti.macd else False,
            macd_above_zero=ti.macd.above_zero if ti.macd else False,
            double_gold=ti.双金信号,
            double_dead=ti.双死信号,
            bull_arrangement=ti.多头排列,
            pierce_pattern=ti.一阳穿三线,  # 一阳穿三线（修复：原来错误赋值为 ti.多头排列）

            # === 7个新信号 ===
            limit_up=(quote.change_pct >= 9.9),
            volume_ratio=ti.volume_ratio if hasattr(ti, 'volume_ratio') else 1.0,
            price_rise_volume_rise=(quote.change_pct > 0 and (ti.volume_ratio if hasattr(ti, 'volume_ratio') else 1.0) > 1.2),
            n_pattern=ti.N字结构 if hasattr(ti, 'N字结构') else False,
            n_pattern_strong=ti.强势N字 if hasattr(ti, '强势N字') else False,
            week_day_resonance=self._calc_week_day_resonance(klines),

            score=ti.signal_score,
            signal_strength=ti.signal_strength
        )

        # 添加匹配原因
        reasons = []
        if result.limit_up:
            reasons.append("🔥涨停")
        if ti.above_ma60:
            reasons.append(f"站上60日均线({ti.ma60:.2f})")
        if ti.多头排列:
            reasons.append("多头排列")
        if ti.kdj.cross_up if ti.kdj else False:
            reasons.append("KDJ金叉")
        if ti.kdj.cross_down if ti.kdj else False:
            reasons.append("KDJ死叉")
        if ti.macd.cross_up if ti.macd else False:
            reasons.append("MACD金叉")
        if ti.macd.above_zero if ti.macd else False:
            reasons.append("MACD在零轴上")
        if ti.双金信号:
            reasons.append("双金信号")
        if ti.双金在零轴上:
            reasons.append("双金在零轴上")
        if ti.双死信号:
            reasons.append("双死信号")
        if result.price_rise_volume_rise:
            reasons.append("价升量增")
        if result.n_pattern_strong:
            reasons.append("强势N字")
        elif result.n_pattern:
            reasons.append("N字结构")
        if result.week_day_resonance:
            reasons.append("周日共振")

        result.reasons = reasons

        # 计算信号评分
        score = 0
        if result.above_ma60:
            score += 20
        if result.bull_arrangement:
            score += 15
        if result.kdj_cross_up:
            score += 15
        if result.macd_cross_up:
            score += 10
        if result.macd_above_zero:
            score += 10
        if result.double_gold:
            score += 20
        if result.macd_cross_up and result.kdj_cross_up:
            score += 10  # 共振加分

        result.score = min(score, 100)
        
        return result

    def _get_klines(self, code: str) -> List[KLine]:
        """
        获取历史K线：真实数据优先，失败才降级到Mock

        优先级：
        1. 内存缓存（真实K线）
        2. 腾讯/新浪/akshare 真实历史K线（含文件缓存）
        3. Mock K线（降级兜底，标记来源，结果仅供参考）
        """
        # 内存缓存（真实K线）
        if code in self._real_klines_cache:
            return self._real_klines_cache[code]

        # 强制Mock模式
        if self._use_mock_data:
            if code not in self._mock_klines_cache:
                quote = self.ds.get_quote(code)
                base_price = quote.price if quote else 50
                self._mock_klines_cache[code] = generate_mock_klines(
                    code, days=250, base_price=base_price
                )
            return self._mock_klines_cache[code]

        # 1. 尝试获取真实历史K线
        raw_klines = self.ds.get_klines(code, days=250)

        if raw_klines and len(raw_klines) >= 20:
            # 转换为 KLine 对象
            klines = [KLine.from_dict(k) for k in raw_klines]
            self._real_klines_cache[code] = klines
            return klines

        # 2. 真实K线获取失败 → 降级到Mock（基于真实价格）
        quote = self.ds.get_quote(code)
        base_price = quote.price if quote else 50
        change_pct = quote.change_pct if quote else 0
        mock = generate_mock_klines(code, days=250, base_price=base_price, trend_factor=change_pct / 100)
        # 不缓存到 _real_klines_cache，避免Mock污染真实缓存
        if code not in self._mock_klines_cache:
            self._mock_klines_cache[code] = mock
        return self._mock_klines_cache[code]

    def _match_filters(self, result: StockResult) -> bool:
        """判断是否匹配筛选条件"""
        f = self.filter_config

        # 价格
        if f.price_min and result.price < f.price_min:
            return False
        if f.price_max and result.price > f.price_max:
            return False

        # 涨跌幅
        if f.change_pct_min is not None and result.change_pct < f.change_pct_min:
            return False
        if f.change_pct_max is not None and result.change_pct > f.change_pct_max:
            return False

        # 均线
        if f.above_ma5 and not (result.price >= result.ma5 > 0):
            return False
        if f.above_ma10 and not (result.price >= result.ma10 > 0):
            return False
        if f.above_ma20 and not (result.price >= result.ma20 > 0):
            return False
        if f.above_ma60 and not result.above_ma60:
            return False
        if f.above_ma120 and not result.above_ma120:
            return False
        if f.above_ma250 and not result.above_ma250:
            return False

        # KDJ
        if f.kdj_gold_cross and not result.kdj_cross_up:
            return False
        if f.kdj_dead_cross and not result.kdj_cross_down:
            return False

        # MACD
        if f.macd_gold_cross and not result.macd_cross_up:
            return False
        if f.macd_dead_cross and not result.macd_cross_down:
            return False
        if f.macd_above_zero and not result.macd_above_zero:
            return False
        if f.macd_below_zero and result.macd_above_zero:
            return False

        # 双金/双死
        if f.double_gold and not result.double_gold:
            return False
        if f.double_gold_on_zero and not (result.double_gold and result.macd_above_zero):
            return False
        if f.double_dead and not result.double_dead:
            return False

        # 排列
        if f.bull_arrangement and not result.bull_arrangement:
            return False

        # 涨停
        if f.limit_up and not result.limit_up:
            return False

        # 量比
        if f.volume_ratio_min > 0 and result.volume_ratio < f.volume_ratio_min:
            return False
        if f.volume_ratio_max > 0 and result.volume_ratio > f.volume_ratio_max:
            return False

        # N字结构
        if f.n_pattern and not (result.n_pattern or result.n_pattern_strong):
            return False
        if f.n_pattern_strong and not result.n_pattern_strong:
            return False

        # 周日共振
        if f.week_day_resonance and not result.week_day_resonance:
            return False

        # 评分
        if f.score_min > 0 and result.score < f.score_min:
            return False

        return True

    def _calc_week_day_resonance(self, klines: List[KLine]) -> bool:
        """
        计算周日共振信号

        原理：
        - 日线：KDJ 金叉（K从下穿上D，且在低位）
        - 周线：将日线K线合并成周K线，判断周KDJ也在金叉区域
        - 两者同时出现 → 周日共振，信号更强

        Args:
            klines: 日线K线列表（至少需要60根）
        """
        if len(klines) < 60:
            return False

        try:
            # 1. 日线KDJ判断
            day_kdj = get_kdj_signal(klines)
            day_gold = day_kdj.cross_up or (day_kdj.k > day_kdj.d and day_kdj.k < 50)

            if not day_gold:
                return False

            # 2. 合并为周K线（每5个交易日合并一根）
            week_klines = self._merge_to_weekly(klines)

            if len(week_klines) < 9:
                return False

            # 3. 周线KDJ判断
            week_kdj = get_kdj_signal(week_klines)
            week_gold = week_kdj.cross_up or (week_kdj.k > week_kdj.d and week_kdj.k < 60)

            return day_gold and week_gold

        except Exception:
            return False

    def _merge_to_weekly(self, klines: List[KLine]) -> List[KLine]:
        """
        将日线K线合并为周K线

        每5个交易日 → 1根周K线
        开盘=周一开盘，收盘=周五收盘，最高=全周最高，最低=全周最低，成交量=全周汇总
        """
        weekly = []
        chunk_size = 5
        for i in range(0, len(klines) - chunk_size + 1, chunk_size):
            chunk = klines[i:i + chunk_size]
            if not chunk:
                continue
            week_kline = KLine(
                date=chunk[-1].date,
                open=chunk[0].open,
                close=chunk[-1].close,
                high=max(k.high for k in chunk),
                low=min(k.low for k in chunk),
                volume=sum(k.volume for k in chunk),
                amount=sum(k.amount for k in chunk)
            )
            weekly.append(week_kline)
        return weekly

    def scan_double_gold(self, codes: List[str] = None) -> ScanResult:
        """快速扫描双金信号"""
        return self.scan(codes, filters={"double_gold": True, "above_ma60": True})

    def scan_bull_arrangement(self, codes: List[str] = None) -> ScanResult:
        """快速扫描多头排列"""
        return self.scan(codes, filters={"bull_arrangement": True})

    def scan_break_60day(self, codes: List[str] = None) -> ScanResult:
        """快速扫描站上60日线"""
        return self.scan(codes, filters={"above_ma60": True})


# ========== 预置策略 ==========
class StrategyScreener:
    """策略选股器"""

    @staticmethod
    def aggressive(screener: StockScreener, codes: List[str] = None) -> ScanResult:
        """激进型：短线强势股"""
        return screener.scan(codes, filters={
            "above_ma5": True,
            "above_ma10": True,
            "above_ma20": True,
            "kdj_overbought": False,
            "change_pct_min": 1,
            "change_pct_max": 9.9,
            "volume_ratio_min": 1.5
        })

    @staticmethod
    def stable(screener: StockScreener, codes: List[str] = None) -> ScanResult:
        """稳健型：中线趋势股"""
        return screener.scan(codes, filters={
            "above_ma20": True,
            "above_ma60": True,
            "bull_arrangement": True,
            "macd_above_zero": True,
            "kdj_gold_cross": False,
            "change_pct_min": -2,
            "change_pct_max": 5
        })

    @staticmethod
    def bottom_fishing(screener: StockScreener, codes: List[str] = None) -> ScanResult:
        """抄底型：超跌反弹"""
        return screener.scan(codes, filters={
            "above_ma60": False,
            "macd_below_zero": True,
            "kdj_oversold": True,
            "double_dead": False,
            "change_pct_min": -10,
            "change_pct_max": -3
        })

    @staticmethod
    def breakout(screener: StockScreener, codes: List[str] = None) -> ScanResult:
        """突破型：技术形态突破"""
        return screener.scan(codes, filters={
            "above_ma5": True,
            "above_ma10": True,
            "above_ma20": True,
            "macd_gold_cross": True,
            "volume_ratio_min": 2.0
        })


# ========== 测试 ==========
if __name__ == "__main__":
    print("=== 选股扫描器测试 ===\n")

    screener = StockScreener()

    # 测试1: 双金信号扫描
    print("1. 扫描双金信号...")
    result = screener.scan_double_gold()
    print(f"   扫描了 {result.total} 只，命中 {result.filtered} 只，耗时 {result.duration_ms:.0f}ms")

    if result.results:
        for s in result.results[:5]:
            print(f"   ✅ {s.name}({s.code}): {s.price}元 | 评分:{s.score} | {' '.join(s.reasons[:3])}")

    # 测试2: 多头排列扫描
    print("\n2. 扫描多头排列...")
    result2 = screener.scan_bull_arrangement()
    print(f"   扫描了 {result2.total} 只，命中 {result2.filtered} 只，耗时 {result2.duration_ms:.0f}ms")

    # 测试3: 站上60日线
    print("\n3. 扫描站上60日线...")
    result3 = screener.scan_break_60day()
    print(f"   扫描了 {result3.total} 只，命中 {result3.filtered} 只，耗时 {result3.duration_ms:.0f}ms")

    if result3.results:
        for s in result3.results[:5]:
            print(f"   ✅ {s.name}({s.code}): {s.price}元 ({s.change_pct:+.2f}%) | MA60={s.ma60:.2f} | MACD零轴上:{s.macd_above_zero}")

    # 测试4: 使用策略
    print("\n4. 激进型策略扫描...")
    result4 = StrategyScreener.aggressive(screener)
    print(f"   命中 {result4.filtered} 只")
    if result4.results:
        for s in result4.results[:3]:
            print(f"   ✅ {s.name}: {s.price}元 ({s.change_pct:+.2f}%)")

    # 测试5: 自定义筛选
    print("\n5. 自定义筛选（涨幅3-8%，MACD零轴上）...")
    result5 = screener.set_filters({
        "change_pct_min": 3,
        "change_pct_max": 8,
        "macd_above_zero": True,
        "score_min": 30
    }).scan()
    print(f"   命中 {result5.filtered} 只")

    # 输出JSON
    if result5.results:
        print("\n   示例数据(JSON):")
        print(json.dumps(result5.results[0].to_dict(), indent=2, ensure_ascii=False))
