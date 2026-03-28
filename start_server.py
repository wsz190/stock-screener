#!/usr/bin/env python3
"""
启动王炸选股系统服务器
"""

import os
import sys
import time

# 添加项目路径
sys.path.insert(0, os.path.abspath('.'))

from src.api.server import run_server

if __name__ == "__main__":
    print("🚀 启动王炸智能选股系统 API服务...")
    print("   实时数据源: 腾讯财经 + 新浪财经")
    print("   技术指标: KDJ + MACD + 均线系统")
    print("   选股策略: 双金信号 + 强势突破 + 多头排列")
    run_server(host="0.0.0.0", port=8765)