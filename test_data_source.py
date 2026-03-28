#!/usr/bin/env python3
"""
测试数据源连接状态
"""

import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.abspath('.'))

from src.data.data_source import get_data_source

def test_data_source():
    print("=== 王炸选股系统 - 数据源连接测试 ===\n")
    
    ds = get_data_source()
    
    # 1. 检查数据源状态
    print("1. 数据源状态:")
    status = ds.get_source_status()
    for src, info in status.items():
        avail = "✅" if info['available'] else "❌"
        print(f"   {avail} {src}: 可用={info['available']}, 平均延迟={info['avg_latency']:.1f}ms")
    
    # 2. 测试单只股票获取
    print("\n2. 测试实时行情获取:")
    test_codes = ["002459", "300750", "600519"]  # 晶澳科技, 宁德时代, 贵州茅台
    
    for code in test_codes:
        quote = ds.get_quote(code)
        if quote:
            source_icon = "📊" if quote.source == "tencent" else "📈" if quote.source == "sina" else "🤖"
            print(f"   {source_icon} {quote.name}({quote.code}): {quote.price}元 ({quote.change_pct:+.2f}%) - 来源:{quote.source}")
        else:
            print(f"   ❌ {code}: 获取失败")
    
    # 3. 测试市场概览
    print("\n3. 测试市场指数:")
    summary = ds.get_market_summary()
    for code, info in summary.items():
        arrow = "📈" if info['change_pct'] >= 0 else "📉"
        print(f"   {arrow} {info['name']}: {info['price']} ({info['change_pct']:+.2f}%)")
    
    # 4. 测试K线数据获取
    print("\n4. 测试历史K线获取:")
    for code in test_codes:
        klines = ds.get_klines(code, days=20)
        if klines and len(klines) >= 10:
            print(f"   ✅ {code}: 获取到{len(klines)}条K线数据 (最近:{klines[-1]['date']})")
        else:
            print(f"   ⚠️ {code}: K线数据不足，使用模拟数据")
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    test_data_source()