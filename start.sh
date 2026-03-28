#!/bin/bash
# 王炸智能选股系统 - 一键启动脚本

echo "🚀 启动王炸智能选股系统..."
echo ""

cd "$(dirname "$0")"

# 启动API服务
echo "📡 启动API服务..."
echo "   访问地址: http://localhost:8765"
echo "   API文档: http://localhost:8765/docs"
echo ""
echo "按 Ctrl+C 停止服务"
echo ""

python3 api/server.py
