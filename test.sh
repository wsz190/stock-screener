#!/bin/bash
# 王炸智能选股系统 - 测试脚本

echo "=== 王炸智能选股系统 - API测试 ==="
echo ""

API="http://localhost:8765"

echo "1. 健康检查..."
curl -s "$API/health"
echo ""
echo ""

echo "2. 市场概览..."
curl -s "$API/market"
echo ""
echo ""

echo "3. 股票行情(002459)..."
curl -s "$API/quote/002459"
echo ""
echo ""

echo "4. 双金信号扫描..."
curl -s -X POST "$API/scan/double-gold"
echo ""
echo ""

echo "5. 60日线扫描..."
curl -s -X POST "$API/scan/break-60day"
echo ""
echo ""

echo "6. 激进型策略..."
curl -s -X POST "$API/scan" -H "Content-Type: application/json" -d '{"strategy":"aggressive"}'
echo ""
echo ""

echo "=== 测试完成 ==="
