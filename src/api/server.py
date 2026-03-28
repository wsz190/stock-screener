"""
王炸智能选股系统 - FastAPI 服务端
提供 REST API 接口
"""

import os
import sys
import time
import json
from typing import Optional, List

# 添加项目路径
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from fastapi import FastAPI, Depends
from fastapi.security import HTTPBearer
from api.auth import register as auth_register, login as auth_login, logout as auth_logout
from api.auth import get_user_info, update_user_profile, delete_user, get_current_user, refresh_token as auth_refresh_token
from api.auth import get_login_history
from api.auth import UserRegister, UserLogin, UserUpdate
from fastapi import HTTPException, Query, Body, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn
import os

from scanner.screener import StockScreener, StrategyScreener, FilterConfig, ScanResult
from data.data_source import get_data_source, DataSourceManager

# ========== FastAPI 应用 ==========
app = FastAPI(
    title="王炸智能选股系统",
    description="基于刘昌松技术分析体系的智能选股API",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局扫描器
_screener: Optional[StockScreener] = None

# 获取Web目录路径
_web_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

def get_screener() -> StockScreener:
    global _screener
    if _screener is None:
        _screener = StockScreener()
    return _screener

# ========== 请求/响应模型 ==========
class FilterRequest(BaseModel):
    """筛选请求"""
    above_ma5: Optional[bool] = None
    above_ma10: Optional[bool] = None
    above_ma20: Optional[bool] = None
    above_ma60: Optional[bool] = None
    above_ma120: Optional[bool] = None
    above_ma250: Optional[bool] = None
    kdj_gold_cross: Optional[bool] = None
    kdj_dead_cross: Optional[bool] = None
    kdj_oversold: Optional[bool] = None
    kdj_overbought: Optional[bool] = None
    macd_gold_cross: Optional[bool] = None
    macd_dead_cross: Optional[bool] = None
    macd_above_zero: Optional[bool] = None
    macd_below_zero: Optional[bool] = None
    double_gold: Optional[bool] = None
    double_gold_on_zero: Optional[bool] = None
    double_dead: Optional[bool] = None
    bull_arrangement: Optional[bool] = None
    change_pct_min: Optional[float] = None
    change_pct_max: Optional[float] = None
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    volume_ratio_min: Optional[float] = None
    score_min: Optional[int] = None
    # === 7个新筛选条件 ===
    limit_up: Optional[bool] = None
    n_pattern: Optional[bool] = None
    n_pattern_strong: Optional[bool] = None
    pierce_pattern: Optional[bool] = None
    price_rise_volume_rise: Optional[bool] = None
    week_day_resonance: Optional[bool] = None

class ScanRequest(BaseModel):
    """扫描请求"""
    filters: Optional[FilterRequest] = None
    codes: Optional[List[str]] = None
    limit: int = 100
    strategy: Optional[str] = None  # aggressive / stable / bottom_fishing / breakout

# ========== API 路由 ==========

@app.get("/")
async def root():
    """Web界面入口"""
    return FileResponse(os.path.join(_web_dir, "index.html"))

@app.get("/web")
async def web_index():
    """Web界面"""
    return FileResponse(os.path.join(_web_dir, "index.html"))


@app.get("/api/info")
async def api_info():
    """API信息"""
    return {
        "name": "王炸智能选股系统",
        "version": "2.0.0",
        "description": "基于刘昌松技术分析体系的智能选股API",
        "endpoints": {
            "GET /": "Web界面入口",
            "GET /health": "健康检查",
            "GET /market": "市场概览",
            "GET /quote/{code}": "获取股票行情",
            "POST /scan": "执行选股扫描",
            "POST /scan/double-gold": "快速双金扫描",
            "POST /scan/break-60day": "快速60日线扫描",
            "POST /scan/bull-arrangement": "快速多头排列扫描",
            "POST /scan/limit-up": "快速涨停扫描",
            "GET /strategies": "可用策略列表",
            "GET /datasource/status": "数据源状态",
            "GET /datasource/test": "数据源测试"
        }
    }



# ========== 认证接口 ==========

@app.post("/api/auth/register")
async def api_register(request: Request, user: UserRegister = Body(...)):
    """用户注册"""
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    return auth_register(user, ip, ua)

@app.post("/api/auth/login")
async def api_login(request: Request, user: UserLogin = Body(...)):
    """用户登录"""
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    return auth_login(user, ip, ua)

@app.post("/api/auth/logout")
async def api_logout(username: str = Depends(get_current_user)):
    """用户登出"""
    return auth_logout(username)

@app.post("/api/auth/refresh")
async def api_refresh_token(request: Request):
    """刷新访问令牌"""
    body = await request.json()
    refresh_token = body.get("refresh_token", "")
    if not refresh_token:
        raise HTTPException(status_code=400, detail="缺少refresh_token")
    return auth_refresh_token(refresh_token)

@app.get("/api/auth/me")
async def api_get_me(username: str = Depends(get_current_user)):
    """获取当前用户信息"""
    return get_user_info(username)

@app.put("/api/auth/me")
async def api_update_me(update: UserUpdate = Body(...), username: str = Depends(get_current_user)):
    """更新当前用户信息"""
    return update_user_profile(username, update)

@app.delete("/api/auth/me")
async def api_delete_me(username: str = Depends(get_current_user)):
    """删除当前账户"""
    return delete_user(username)

@app.get("/api/auth/history")
async def api_get_history(username: str = Depends(get_current_user)):
    """获取登录历史"""
    return get_login_history(username)


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok", "timestamp": time.time()}

@app.get("/market")
async def market():
    """获取市场概览"""
    ds = get_data_source()
    summary = ds.get_market_summary()
    status = ds.get_source_status()
    return {
        "indices": summary,
        "data_sources": status,
        "timestamp": time.time()
    }

@app.get("/quote/{code}")
async def quote(code: str):
    """获取单只股票行情"""
    ds = get_data_source()
    q = ds.get_quote(code)
    if q is None:
        raise HTTPException(status_code=404, detail="股票未找到")
    return q.to_dict()

@app.post("/scan")
async def scan(request: ScanRequest = None):
    """执行选股扫描"""
    screener = get_screener()
    screener.set_filters({})  # 重要：每次请求重置过滤器，避免污染

    # 策略快捷方式
    if request and request.strategy:
        if request.strategy == "aggressive":
            result = StrategyScreener.aggressive(screener, request.codes)
        elif request.strategy == "stable":
            result = StrategyScreener.stable(screener, request.codes)
        elif request.strategy == "bottom_fishing":
            result = StrategyScreener.bottom_fishing(screener, request.codes)
        elif request.strategy == "breakout":
            result = StrategyScreener.breakout(screener, request.codes)
        else:
            raise HTTPException(status_code=400, detail=f"未知策略: {request.strategy}")
    else:
        # 自定义筛选
        filters = {}
        if request and request.filters:
            filters = request.filters.model_dump(exclude_none=True)
        result = screener.scan(
            request.codes if request else None,
            limit=request.limit if request else 100,
            filters=filters if filters else None
        )

    return result.to_dict()

@app.post("/scan/double-gold")
async def scan_double_gold(request: Request):
    """快速双金信号扫描"""
    screener = get_screener()
    try:
        body = await request.json()
        codes = body.get("codes")
    except:
        codes = None
    result = screener.scan_double_gold(codes)
    return {"total": result.total, "filtered": result.filtered, "results": result.to_dict()["results"][:50]}

@app.post("/scan/break-60day")
async def scan_break_60day(request: Request):
    """快速站上60日线扫描"""
    screener = get_screener()
    try:
        body = await request.json()
        codes = body.get("codes")
    except:
        codes = None
    result = screener.scan_break_60day(codes)
    return {"total": result.total, "filtered": result.filtered, "results": result.to_dict()["results"][:50]}

@app.post("/scan/bull-arrangement")
async def scan_bull_arrangement(request: Request):
    """快速多头排列扫描"""
    screener = get_screener()
    try:
        body = await request.json()
        codes = body.get("codes")
    except:
        codes = None
    result = screener.scan_bull_arrangement(codes)
    return {"total": result.total, "filtered": result.filtered, "results": result.to_dict()["results"][:50]}

@app.post("/scan/limit-up")
async def scan_limit_up(request: Request):
    """快速涨停扫描"""
    screener = get_screener()
    try:
        body = await request.json()
        codes = body.get("codes")
    except:
        codes = None
    result = screener.scan(codes, filters={"limit_up": True})
    return {"total": result.total, "filtered": result.filtered, "results": result.to_dict()["results"][:50]}



@app.post("/scan/realtime")
async def scan_realtime(request: ScanRequest = None):
    """
    实时快速扫描 - 只获取行情数据，不获取K线
    用于实时监控，秒级响应
    """
    from scanner.screener import StockScreener
    import time

    screener = get_screener()
    codes = screener._get_all_a_stocks()

    # 获取全市场行情（批量，秒级）
    start = time.time()
    quotes = screener.ds.get_batch(codes, max_workers=20)
    elapsed = (time.time() - start) * 1000

    results = []
    for code, quote in quotes.items():
        if not quote or quote.price <= 0:
            continue
        # 只做基础筛选（无需K线）
        filters = {}
        if request and request.filters:
            filters = request.filters.model_dump(exclude_none=True)

        match = True
        pct = quote.change_pct or 0

        # 基础条件过滤
        if filters.get("limit_up") and pct < 9.9:
            match = False
        if filters.get("change_pct_min") is not None and pct < filters["change_pct_min"]:
            match = False
        if filters.get("change_pct_max") is not None and pct > filters["change_pct_max"]:
            match = False
        if match:
            results.append({
                "code": code,
                "name": quote.name,
                "price": quote.price,
                "change_pct": pct,
                "yesterday_close": quote.yesterday_close,
                "high": quote.high,
                "low": quote.low,
                "volume": quote.volume,
                "amount": quote.amount,
                "limit_up": pct >= 9.9,
                "volume_ratio": 0,
                "score": 0,
                "ma5": 0, "ma10": 0, "ma20": 0, "ma60": 0,
                "double_gold": False,
                "bull_arrangement": False,
                "above_ma60": False,
            })

    results.sort(key=lambda x: x["change_pct"], reverse=True)
    limit = request.limit if request and request.limit else 50
    results = results[:limit]

    return {
        "total": len(codes),
        "filtered": len(results),
        "duration_ms": elapsed,
        "results": results,
        "filters": {},
        "timestamp": time.time()
    }


@app.get("/strategies")
async def strategies():
    """获取可用策略"""
    return {
        "strategies": [
            {
                "id": "aggressive",
                "name": "激进型",
                "description": "短线强势股，适合追热点",
                "conditions": ["站上5/10/20日线", "放量1.5倍", "涨幅1-10%", "排除涨停"]
            },
            {
                "id": "stable",
                "name": "稳健型",
                "description": "中线趋势股，适合波段操作",
                "conditions": ["站上20/60日线", "多头排列", "MACD零轴上"]
            },
            {
                "id": "bottom_fishing",
                "name": "抄底型",
                "description": "超跌反弹，风险较高",
                "conditions": ["MACD零轴下", "KDJ超卖", "跌幅3-10%"]
            },
            {
                "id": "breakout",
                "name": "突破型",
                "description": "技术形态突破",
                "conditions": ["突破5/10/20日线", "MACD金叉", "放量2倍"]
            }
        ]
    }

@app.get("/datasource/status")
async def datasource_status():
    """数据源状态"""
    ds = get_data_source()
    return ds.get_source_status()

@app.get("/datasource/test")
async def datasource_test():
    """测试数据源"""
    ds = get_data_source()
    test_codes = ["002459", "300750", "600519"]
    results = {}
    for code in test_codes:
        q = ds.get_quote(code)
        if q:
            results[code] = {
                "name": q.name,
                "price": q.price,
                "change_pct": q.change_pct,
                "source": q.source
            }
    return {
        "test_results": results,
        "sources": ds.get_source_status()
    }


@app.get("/analyze/{code}")
async def analyze_stock(code: str):
    """
    单只股票技术分析（含均线/KDJ/MACD/评分）

    Returns:
        {quote, indicators, klines_count, data_source}
    """
    ds = get_data_source()
    screener = get_screener()

    # 获取实时行情
    q = ds.get_quote(code)
    if q is None:
        raise HTTPException(status_code=404, detail=f"股票 {code} 未找到")

    # 获取历史K线
    raw_klines = ds.get_klines(code, days=250)
    if raw_klines and len(raw_klines) >= 20:
        from indicators.calculator import KLine, calculate_indicators
        klines = [KLine.from_dict(k) for k in raw_klines]
        ti = calculate_indicators(klines, current_price=q.price)
        data_source = "real"
    else:
        # 降级到Mock
        from indicators.calculator import generate_mock_klines, calculate_indicators
        klines = generate_mock_klines(code, days=250, base_price=q.price)
        ti = calculate_indicators(klines, current_price=q.price)
        raw_klines = [{"date": k.date, "open": k.open, "close": k.close,
                       "high": k.high, "low": k.low, "volume": k.volume} for k in klines]
        data_source = "simulated"

    return {
        "quote": q.to_dict(),
        "indicators": ti.to_dict(),
        "klines": raw_klines[-60:],  # 返回最近60根K线用于绘图
        "klines_count": len(raw_klines),
        "data_source": data_source
    }


@app.get("/klines/{code}")
async def get_klines(code: str, days: int = 250):
    """获取历史K线数据"""
    ds = get_data_source()
    klines = ds.get_klines(code, days=days)

    if not klines:
        # 降级到Mock
        q = ds.get_quote(code)
        from indicators.calculator import generate_mock_klines
        mock = generate_mock_klines(code, days=days, base_price=q.price if q else 50)
        klines = [{"date": k.date, "open": k.open, "close": k.close,
                   "high": k.high, "low": k.low, "volume": k.volume,
                   "amount": k.amount} for k in mock]
        return {"code": code, "klines": klines, "count": len(klines), "source": "simulated"}

    return {"code": code, "klines": klines, "count": len(klines), "source": "real"}

# ========== 启动 ==========
def run_server(host: str = "0.0.0.0", port: int = 8765):
    """启动服务"""
    print(f"\n🚀 启动王炸智能选股系统 API服务...")
    print(f"   访问地址: http://localhost:{port}")
    print(f"   API文档: http://localhost:{port}/docs")
    print(f"\n   按 Ctrl+C 停止服务\n")
    uvicorn.run(app, host=host, port=port, reload=False)

if __name__ == "__main__":
    # 挂载静态资源目录
    app.mount("/assets", StaticFiles(directory=os.path.join(_web_dir, "assets")), name="assets")
    
    run_server()
