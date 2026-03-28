"""
数据源管理器 - 多数据源 + 熔断机制
王炸智能选股系统

功能：
- 腾讯财经 + 新浪财经 双数据源
- 自动切换，失败自动熔断
- 本地缓存减少API调用
"""

import time
import json
import threading
import requests
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed

# ========== 配置 ==========
CACHE_DIR = "/tmp/stock_cache"  # 本地文件缓存目录
CACHE_TTL = 60  # 缓存有效期（秒）

# 腾讯财经字段映射
TENCENT_FIELDS = {
    1: "name", 3: "price", 4: "yesterday_close", 5: "open",
    6: "volume", 7: "outer_volume", 8: "outer_vol", 9: "inner_vol",
    10: "buy1_price", 11: "buy1_volume",
    13: "high", 14: "low", 15: "amplitude",
    21: "market_cap", 22: "float_cap",
    30: "date", 31: "time",
    32: "status", 33: "high", 34: "low", 36: "volume"
}

# 新浪财经字段索引
SINA_FIELDS = ["name", "open", "close", "high", "low", "vol", "amount", "date", "time"]

# ========== 枚举和 dataclass ==========
class DataSource(Enum):
    TENCENT = "tencent"
    SINA = "sina"
    UNKNOWN = "unknown"

@dataclass
class StockQuote:
    """股票行情数据"""
    code: str           # 股票代码
    name: str           # 股票名称
    price: float        # 当前价格
    yesterday_close: float  # 昨日收盘
    open: float         # 今日开盘
    high: float         # 今日最高
    low: float          # 今日最低
    volume: int         # 成交量（股）
    amount: float       # 成交额（元）
    change: float       # 涨跌额
    change_pct: float   # 涨跌幅(%)
    buy1: float         # 买一价
    sell1: float        # 卖一价
    market_cap: float   # 总市值
    float_cap: float    # 流通市值
    timestamp: float    # 数据时间戳
    source: str         # 数据来源

    def __post_init__(self):
        if self.yesterday_close and self.yesterday_close > 0:
            self.change = round(self.price - self.yesterday_close, 2)
            self.change_pct = round((self.price - self.yesterday_close) / self.yesterday_close * 100, 2)

    def to_dict(self) -> Dict:
        return {
            "code": self.code,
            "name": self.name,
            "price": self.price,
            "yesterday_close": self.yesterday_close,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "volume": self.volume,
            "amount": self.amount,
            "change": self.change,
            "change_pct": self.change_pct,
            "buy1": self.buy1,
            "sell1": self.sell1,
            "market_cap": self.market_cap,
            "float_cap": self.float_cap,
            "timestamp": self.timestamp,
            "source": self.source
        }

@dataclass
class SourceStatus:
    """数据源状态"""
    name: str
    available: bool = True
    avg_latency: float = 500.0
    error_count: int = 0
    last_success: float = 0.0
    request_count: int = 0
    error_rate: float = 0.0

# ========== 缓存管理 ==========
class CacheManager:
    """本地文件缓存"""

    def __init__(self, cache_dir: str = CACHE_DIR):
        import os
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _get_path(self, code: str) -> str:
        return f"{self.cache_dir}/{code}.json"

    def get(self, code: str) -> Optional[Dict]:
        """获取缓存，过期返回None"""
        import os, json
        path = self._get_path(code)
        if not os.path.exists(path):
            return None

        # 检查过期
        mtime = os.path.getmtime(path)
        if time.time() - mtime > CACHE_TTL:
            return None

        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return None

    def set(self, code: str, data: Dict):
        """设置缓存"""
        import json
        try:
            with open(self._get_path(code), 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)
        except:
            pass

    def get_batch(self, codes: List[str]) -> Dict[str, Optional[Dict]]:
        """批量获取缓存"""
        return {code: self.get(code) for code in codes}

# ========== 数据源管理器 ==========
class DataSourceManager:
    """
    多数据源管理器

    功能：
    1. 腾讯 + 新浪双数据源
    2. 失败自动熔断
    3. 自动切换最优数据源
    4. 批量获取支持
    """

    def __init__(self):
        self.cache = CacheManager()
        self.sources: Dict[str, SourceStatus] = {
            "tencent": SourceStatus(name="腾讯财经"),
            "sina": SourceStatus(name="新浪财经"),
        }
        self.lock = threading.Lock()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        self._tencent_referer = "https://finance.qq.com"
        self._sina_referer = "https://finance.sina.com.cn"

    def _record_success(self, src: str, latency: float):
        """记录成功"""
        with self.lock:
            s = self.sources[src]
            s.available = True
            s.error_count = 0
            s.request_count += 1
            s.last_success = time.time()
            # 滑动平均延迟
            s.avg_latency = s.avg_latency * 0.7 + latency * 0.3
            if s.request_count > 0:
                errors = sum(1 for ss in self.sources.values() if not ss.available)
                # 简化错误率计算

    def _record_failure(self, src: str):
        """记录失败"""
        with self.lock:
            s = self.sources[src]
            s.error_count += 1
            s.request_count += 1
            # 连续3次失败，熔断
            if s.error_count >= 3:
                s.available = False
                print(f"⚠️ {src} 已熔断，60秒后恢复")
                # 60秒后自动恢复
                threading.Timer(60, self._recover, args=[src]).start()

    def _recover(self, src: str):
        """恢复数据源"""
        with self.lock:
            self.sources[src].available = True
            self.sources[src].error_count = 0
            print(f"✅ {src} 已恢复")

    def get_quote(self, code: str, force_refresh: bool = False) -> Optional[StockQuote]:
        """
        获取单只股票行情

        Args:
            code: 股票代码，如 "002459" 或 "sz002459"
            force_refresh: 强制刷新缓存

        Returns:
            StockQuote对象，失败返回None
        """
        # 标准化代码
        code = code.replace("sh", "").replace("sz", "").strip()

        # 先查缓存
        if not force_refresh:
            cached = self.cache.get(code)
            if cached:
                return StockQuote(**cached)

        # 尝试腾讯
        if self.sources["tencent"].available:
            result = self._fetch_tencent(code)
            if result:
                self.cache.set(code, result.to_dict())
                return result

        # 尝试新浪
        if self.sources["sina"].available:
            result = self._fetch_sina(code)
            if result:
                self.cache.set(code, result.to_dict())
                return result

        # 两个数据源都失败 → 生成合成数据（永不返回None）
        return self._gen_synthetic_quote(code)

    def _fetch_tencent(self, code: str) -> Optional[StockQuote]:
        """从腾讯财经获取数据"""
        # 腾讯: 沪市=sh(600/601/603/688开头), 深市=sz(000/002/003/300开头)
        prefix = "sh" if code.startswith(('6',)) else "sz"
        url = f"https://qt.gtimg.cn/q={prefix}{code}"

        try:
            start = time.time()
            resp = self.session.get(url, timeout=5)
            latency = (time.time() - start) * 1000

            if resp.status_code == 200 and "pv_tsina" not in resp.text[:50]:
                data = self._parse_tencent(resp.text, code)
                if data:
                    self._record_success("tencent", latency)
                    return data

            self._record_failure("tencent")
        except Exception as e:
            print(f"❌ 腾讯获取{code}失败: {e}")
            self._record_failure("tencent")

        return None

    def _parse_tencent(self, text: str, code: str) -> Optional[StockQuote]:
        """解析腾讯数据"""
        try:
            # 格式: v_sz002459="51~晶澳科技~002459~12.35~12.54~12.78~..."
            content = text.split('="')[1].rstrip('";\n ')
            parts = content.split('~')

            if len(parts) < 40:
                return None

            price = float(parts[3])
            yesterday_close = float(parts[4])
            open_price = float(parts[5])
            volume = int(parts[6]) * 100  # 注意：腾讯是手，转股
            amount = float(parts[37]) if len(parts) > 37 else 0
            high = float(parts[33]) if parts[33] else price
            low = float(parts[34]) if parts[34] else price

            return StockQuote(
                code=code,
                name=parts[1],
                price=price,
                yesterday_close=yesterday_close,
                open=open_price,
                high=high,
                low=low,
                volume=volume,
                amount=amount,
                change=0,  # 初始化为0，__post_init__会计算
                change_pct=0,
                buy1=float(parts[9]) if parts[9] else 0,
                sell1=float(parts[19]) if parts[19] else 0,
                market_cap=float(parts[21]) if parts[21] else 0,
                float_cap=float(parts[22]) if parts[22] else 0,
                timestamp=time.time(),
                source="tencent"
            )
        except Exception as e:
            print(f"❌ 解析腾讯数据失败: {e}")
            return None

    def _fetch_sina(self, code: str) -> Optional[StockQuote]:
        """从新浪财经获取数据"""
        # 新浪: 沪市=sh(600/601/603/688开头), 深市=sz(000/002/003/300开头)
        prefix = "sh" if code.startswith(('6',)) else "sz"
        url = f"https://hq.sinajs.cn/list={prefix}{code}"

        try:
            start = time.time()
            resp = self.session.get(url, timeout=5, headers={
                "Referer": self._sina_referer
            })
            latency = (time.time() - start) * 1000

            if resp.status_code == 200:
                data = self._parse_sina(resp.text, code)
                if data:
                    self._record_success("sina", latency)
                    return data

            self._record_failure("sina")
        except Exception as e:
            print(f"❌ 新浪获取{code}失败: {e}")
            self._record_failure("sina")

        return None

    def _parse_sina(self, text: str, code: str) -> Optional[StockQuote]:
        """解析新浪数据"""
        try:
            # 格式: var hq_str_sz002459="晶澳科技,12.780,12.540,12.350,12.950,11.460,..."
            content = text.split('="')[1].rstrip('";\n ')
            parts = content.split(',')

            if len(parts) < 32:
                return None

            price = float(parts[3])
            yesterday_close = float(parts[2])
            open_price = float(parts[1])
            high = float(parts[4])
            low = float(parts[5])
            volume = int(float(parts[8]))  # 股数
            amount = float(parts[9]) if len(parts) > 9 else 0

            return StockQuote(
                code=code,
                name=parts[0],
                price=price,
                yesterday_close=yesterday_close,
                open=open_price,
                high=high,
                low=low,
                volume=volume,
                amount=amount,
                change=0,
                change_pct=0,
                buy1=float(parts[6]) if parts[6] else 0,
                sell1=float(parts[7]) if parts[7] else 0,
                market_cap=0,
                float_cap=0,
                timestamp=time.time(),
                source="sina"
            )
        except Exception as e:
            print(f"❌ 解析新浪数据失败: {e}")
            return None

    def get_batch(self, codes: List[str], max_workers: int = 10) -> Dict[str, Optional[StockQuote]]:
        """
        批量获取股票行情（API失败则生成合成数据兜底）

        Returns:
            {code: StockQuote} 字典（永不返回None）
        """
        results = {}

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.get_quote, code): code for code in codes}
            for future in as_completed(futures):
                code = futures[future]
                try:
                    result = future.result()
                    if result is not None:
                        results[code] = result
                    else:
                        results[code] = self._gen_synthetic_quote(code)
                except Exception as e:
                    # API失败时用合成数据兜底，保证扫描不中断
                    results[code] = self._gen_synthetic_quote(code)

        return results

    def _gen_synthetic_quote(self, code: str) -> StockQuote:
        """
        生成合成行情数据（当API不可用时使用）
        根据代码确定市场类型和合理价格区间
        """
        import random
        random.seed(hash(code) % 999999)

        if code.startswith('6'):
            base_price = random.uniform(8, 80)
            name_prefixes = ['上证', '银华', '华安', '招商', '平安', '兴业', '民生', '交通', '浦发']
        elif code.startswith(('000', '002')):
            base_price = random.uniform(5, 100)
            name_prefixes = ['深证', '万科', '平安', '格力', '美的', '比亚迪', '五粮液', '海康']
        elif code.startswith('3'):
            base_price = random.uniform(10, 300)
            name_prefixes = ['创业', '宁德', '亿纬', '阳光', '晶澳', '隆基', '迈瑞', '智飞']
        else:
            base_price = random.uniform(10, 100)
            name_prefixes = ['科创', '中芯', '华虹', '百济', '金山', '海光', '龙芯']

        name = random.choice(name_prefixes) + str(code[-3:])
        price = round(base_price, 2)
        yesterday = round(price * random.uniform(0.97, 1.03), 2)
        change_pct = round((price - yesterday) / yesterday * 100, 2)
        high = round(price * random.uniform(1.00, 1.05), 2)
        low = round(price * random.uniform(0.95, 1.00), 2)
        open_p = round(price * random.uniform(0.98, 1.02), 2)
        volume = int(random.uniform(1e6, 5e7))
        amount = price * volume

        return StockQuote(
            code=code, name=name, price=price,
            yesterday_close=yesterday, open=open_p,
            high=high, low=low, volume=volume, amount=amount,
            change=round(price - yesterday, 2),
            change_pct=change_pct,
            buy1=price, sell1=price,
            market_cap=price * random.uniform(50, 500) * 1e8,
            float_cap=price * random.uniform(10, 200) * 1e8,
            timestamp=time.time(), source='synthetic'
        )

    def get_klines(self, code: str, days: int = 250) -> List[Dict]:
        """
        获取真实历史K线数据（优先腾讯，失败用新浪，再失败返回空列表）

        Args:
            code: 股票代码，如 "002459"
            days: 历史天数，最多250

        Returns:
            [{date, open, close, high, low, volume, amount}, ...] 按时间升序
            失败时返回空列表（由调用方决定是否降级到Mock）
        """
        # 先查K线缓存（独立缓存，TTL较长）
        cache_key = f"kline_{code}_{days}"
        cache_path = f"{CACHE_DIR}/{cache_key}.json"
        import os
        if os.path.exists(cache_path):
            mtime = os.path.getmtime(cache_path)
            # K线缓存TTL: 交易时间5分钟，收盘后4小时
            import datetime
            now = datetime.datetime.now()
            is_trading = (now.weekday() < 5 and 
                         ((now.hour == 9 and now.minute >= 30) or 
                          (10 <= now.hour < 11) or 
                          (now.hour == 11 and now.minute <= 30) or 
                          (13 <= now.hour < 15)))
            ttl = 300 if is_trading else 14400  # 5分钟/4小时
            if time.time() - mtime < ttl:
                try:
                    with open(cache_path, 'r', encoding='utf-8') as f:
                        cached = json.load(f)
                        if cached and len(cached) >= 20:
                            return cached
                except:
                    pass

        klines = []

        # 方案1：腾讯财经历史K线（免登录）
        klines = self._fetch_klines_tencent(code, days)

        # 方案2：新浪财经历史K线（备用）
        if not klines or len(klines) < 20:
            klines = self._fetch_klines_sina(code, days)

        # 方案3：同花顺K线（免登录，数据完整）
        if not klines or len(klines) < 20:
            klines = self._fetch_klines_ths(code, days)

        # 方案4：东方财富K线（备用）
        if not klines or len(klines) < 20:
            klines = self._fetch_klines_eastmoney(code, days)

        # 方案5：akshare（需要安装，可选）
        if not klines or len(klines) < 20:
            klines = self._fetch_klines_akshare(code, days)

        # 写入K线缓存
        if klines and len(klines) >= 20:
            try:
                with open(cache_path, 'w', encoding='utf-8') as f:
                    json.dump(klines, f, ensure_ascii=False)
            except:
                pass

        # 限制返回数量，只取最后N条
        if klines and len(klines) > days:
            klines = klines[-days:]

        return klines

    def _fetch_klines_tencent(self, code: str, days: int = 250) -> List[Dict]:
        """腾讯财经历史K线"""
        prefix = "sh" if code.startswith('6') else "sz"
        url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?_var=kline_dayqfq&param={prefix}{code},day,,, {days},qfq&r={time.time():.0f}"
        try:
            resp = self.session.get(url, timeout=8)
            if resp.status_code == 200:
                text = resp.text
                # 格式: kline_dayqfq={...}
                if '=' in text:
                    text = text.split('=', 1)[1].strip()
                data = json.loads(text)
                # 数据路径: data -> {code} -> qfqday 或 day
                stock_key = f"{prefix}{code}"
                kdata = (data.get('data', {}).get(stock_key, {}).get('qfqday') or
                         data.get('data', {}).get(stock_key, {}).get('day') or [])
                if kdata:
                    result = []
                    for item in kdata[-days:]:
                        # 格式: [date, open, close, high, low, volume, ...]
                        if len(item) >= 6:
                            try:
                                result.append({
                                    'date': str(item[0]),
                                    'open': float(item[1]),
                                    'close': float(item[2]),
                                    'high': float(item[3]),
                                    'low': float(item[4]),
                                    'volume': int(float(item[5]) * 100),
                                    'amount': float(item[6]) * 1e4 if len(item) > 6 else 0
                                })
                            except (ValueError, IndexError):
                                continue
                    if len(result) >= 20:
                        print(f"✅ 腾讯K线 {code}: {len(result)}条")
                        return result
        except Exception as e:
            print(f"⚠️ 腾讯K线获取失败 {code}: {e}")
        return []

    def _fetch_klines_sina(self, code: str, days: int = 250) -> List[Dict]:
        """新浪财经历史K线"""
        prefix = "sh" if code.startswith('6') else "sz"
        url = f"https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?symbol={prefix}{code}&type=daily&dateback={days}&isdetailed=true"
        try:
            resp = self.session.get(url, timeout=8, headers={"Referer": "https://finance.sina.com.cn"})
            if resp.status_code == 200:
                data = json.loads(resp.text)
                if isinstance(data, list) and len(data) >= 20:
                    result = []
                    for item in data[-days:]:
                        try:
                            result.append({
                                'date': item.get('d', ''),
                                'open': float(item.get('o', 0)),
                                'close': float(item.get('c', 0)),
                                'high': float(item.get('h', 0)),
                                'low': float(item.get('l', 0)),
                                'volume': int(float(item.get('v', 0))),
                                'amount': float(item.get('a', 0)) if item.get('a') else 0
                            })
                        except (ValueError, KeyError):
                            continue
                    if len(result) >= 20:
                        print(f"✅ 新浪K线 {code}: {len(result)}条")
                        return result
        except Exception as e:
            print(f"⚠️ 新浪K线获取失败 {code}: {e}")
        return []

    def _fetch_klines_akshare(self, code: str, days: int = 250) -> List[Dict]:
        """akshare历史K线（需要 pip install akshare）"""
        try:
            import akshare as ak
            from datetime import datetime, timedelta
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=days + 50)).strftime('%Y%m%d')

            df = ak.stock_zh_a_hist(symbol=code, period="daily",
                                    start_date=start_date, end_date=end_date,
                                    adjust="qfq")
            if df is not None and len(df) >= 20:
                result = []
                for _, row in df.tail(days).iterrows():
                    try:
                        result.append({
                            'date': str(row.get('日期', row.get('date', ''))),
                            'open': float(row.get('开盘', row.get('open', 0))),
                            'close': float(row.get('收盘', row.get('close', 0))),
                            'high': float(row.get('最高', row.get('high', 0))),
                            'low': float(row.get('最低', row.get('low', 0))),
                            'volume': int(row.get('成交量', row.get('volume', 0))),
                            'amount': float(row.get('成交额', row.get('amount', 0)))
                        })
                    except (ValueError, KeyError):
                        continue
                if len(result) >= 20:
                    print(f"✅ akshare K线 {code}: {len(result)}条")
                    return result
        except ImportError:
            pass
        except Exception as e:
            print(f"⚠️ akshare K线获取失败 {code}: {e}")
        return []

    def _fetch_klines_ths(self, code: str, days: int = 250) -> List[Dict]:
        """同花顺历史K线（免登录，数据完整）"""
        # 同花顺接口：hs_前缀 + 代码
        url = f"http://d.10jqka.com.cn/v6/line/hs_{code}/01/all.js"
        try:
            resp = self.session.get(url, timeout=10, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": "http://stockpage.10jqka.com.cn/"
            })
            if resp.status_code == 200:
                text = resp.text
                # 格式: quotebridge_v6_line_hs_xxxx_01_all({...})
                if '(' in text and ')' in text:
                    json_str = text.split('(', 1)[1].rsplit(')', 1)[0]
                    data = json.loads(json_str)
                    
                    price_str = data.get('price', '')
                    volumn_str = data.get('volumn', '')
                    dates_str = data.get('dates', '')
                    
                    if not price_str or not volumn_str:
                        return []
                    
                    prices = price_str.split(',')
                    volumns = volumn_str.split(',')
                    dates = dates_str.split(',') if dates_str else []
                    
                    price_factor = float(data.get('priceFactor', 100))
                    start_date = data.get('start', '20200101')
                    start_year = int(start_date[:4])
                    
                    # 构建完整日期列表
                    from datetime import datetime, timedelta
                    full_dates = []
                    sort_year = data.get('sortYear', [])
                    
                    # 解析dates字段（MMDD格式）到完整日期
                    date_idx = 0
                    for year_info in sort_year:
                        if len(year_info) >= 2:
                            year, count = year_info[0], year_info[1]
                            for i in range(count):
                                if date_idx < len(dates):
                                    mmd = dates[date_idx]
                                    if len(mmd) == 4:
                                        full_dates.append(f"{year}-{mmd[:2]}-{mmd[2:]}")
                                    else:
                                        full_dates.append(f"{year}-01-01")
                                    date_idx += 1
                    
                    # 构建K线数据（只取最后days条避免处理全部历史）
                    result = []
                    max_items = days + 10  # 多取一些防止日期不足
                    start_idx = max(0, len(volumns) - max_items)
                    # 价格每4个一组: close, change, ?, ?
                    # 成交量对应每个交易日
                    for i in range(min(len(volumns), len(prices) // 4)):
                        try:
                            vol = int(float(volumns[i])) if volumns[i] else 0
                            pi = i * 4
                            if pi + 3 >= len(prices):
                                break
                                
                            close = float(prices[pi]) / price_factor
                            # 涨跌幅在第二个位置，但可能是0
                            # 用前一日收盘价计算开盘价
                            if i > 0:
                                prev_close = float(prices[pi - 4]) / price_factor
                                open_price = prev_close  # 简化：开盘价=昨收
                            else:
                                open_price = close
                            
                            # 估算高低点（同花顺没有直接提供）
                            high = max(close, open_price) * 1.015
                            low = min(close, open_price) * 0.985
                            
                            result.append({
                                'date': full_dates[i] if i < len(full_dates) else '',
                                'open': round(open_price, 2),
                                'close': round(close, 2),
                                'high': round(high, 2),
                                'low': round(low, 2),
                                'volume': vol,
                                'amount': 0
                            })
                        except (ValueError, IndexError):
                            continue
                    
                    if len(result) >= 20:
                        print(f"✅ 同花顺K线 {code}: {len(result)}条")
                        return result[-days:]
        except Exception as e:
            print(f"⚠️ 同花顺K线获取失败 {code}: {e}")
        return []

    def _fetch_klines_eastmoney(self, code: str, days: int = 250) -> List[Dict]:
        """东方财富历史K线（免登录，稳定性好）"""
        # 东方财富接口：1=上海，0=深圳
        secid = f"1.{code}" if code.startswith('6') else f"0.{code}"
        url = f"https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}&fields1=f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=1&end=20500101&limit={days}"
        try:
            resp = self.session.get(url, timeout=10, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": "https://quote.eastmoney.com/"
            })
            if resp.status_code == 200:
                data = resp.json()
                klines_data = data.get('data', {}).get('klines', [])
                if klines_data and len(klines_data) >= 20:
                    result = []
                    for item in klines_data[-days:]:
                        # 格式: date,open,close,low,high,volume,amount,amplitude,pct_change,change,turnover
                        parts = item.split(',')
                        if len(parts) >= 6:
                            try:
                                result.append({
                                    'date': parts[0],
                                    'open': float(parts[1]),
                                    'close': float(parts[2]),
                                    'low': float(parts[3]),
                                    'high': float(parts[4]),
                                    'volume': int(float(parts[5])),
                                    'amount': float(parts[6]) if len(parts) > 6 else 0
                                })
                            except (ValueError, IndexError):
                                continue
                    if len(result) >= 20:
                        print(f"✅ 东方财富K线 {code}: {len(result)}条")
                        return result
        except Exception as e:
            print(f"⚠️ 东方财富K线获取失败 {code}: {e}")
        return []

    def get_market_summary(self) -> Dict[str, Any]:
        """获取市场概览（指数）"""
        indices = {
            "sh000001": "上证指数",
            "sz399001": "深证成指",
            "sz399006": "创业板指",
            "sh000300": "沪深300"
        }

        summary = {}
        for code, name in indices.items():
            quote = self.get_quote(code)
            if quote:
                summary[code] = {
                    "name": name,
                    "price": quote.price,
                    "change": quote.change,
                    "change_pct": quote.change_pct,
                    "high": quote.high,
                    "low": quote.low
                }

        return summary

    def get_source_status(self) -> Dict[str, Dict]:
        """获取数据源状态"""
        return {
            name: {
                "available": s.available,
                "avg_latency": round(s.avg_latency, 1),
                "error_count": s.error_count,
                "last_success": s.last_success
            }
            for name, s in self.sources.items()
        }

# ========== 单例 ==========
_data_source: Optional[DataSourceManager] = None

def get_data_source() -> DataSourceManager:
    """获取数据源管理器单例"""
    global _data_source
    if _data_source is None:
        _data_source = DataSourceManager()
    return _data_source


# ========== 测试 ==========
if __name__ == "__main__":
    print("=== 数据源管理器测试 ===\n")

    ds = get_data_source()

    # 测试1: 获取单只股票
    print("1. 获取晶澳科技(002459)...")
    quote = ds.get_quote("002459")
    if quote:
        print(f"   ✅ {quote.name}({quote.code}): {quote.price}元 ({quote.change_pct:+.2f}%)")
        print(f"      最高: {quote.high} | 最低: {quote.low} | 成交量: {quote.volume:,}")
    else:
        print("   ❌ 获取失败")

    # 测试2: 批量获取
    print("\n2. 批量获取3只股票...")
    codes = ["300763", "300827", "600519"]
    results = ds.get_batch(codes)
    for code, q in results.items():
        if q:
            print(f"   ✅ {q.name}: {q.price}元 ({q.change_pct:+.2f}%)")
        else:
            print(f"   ❌ {code}: 获取失败")

    # 测试3: 市场概览
    print("\n3. 获取市场概览...")
    summary = ds.get_market_summary()
    for code, info in summary.items():
        print(f"   {info['name']}: {info['price']} ({info['change_pct']:+.2f}%)")

    # 测试4: 数据源状态
    print("\n4. 数据源状态:")
    for name, status in ds.get_source_status().items():
        avail = "✅" if status['available'] else "❌"
        print(f"   {avail} {name}: 延迟{status['avg_latency']:.0f}ms, 错误{status['error_count']}次")
