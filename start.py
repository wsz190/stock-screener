#!/usr/bin/env python3
"""
王炸智能选股系统 - 统一启动入口 v2.0

修复内容：
✅ 真实历史K线数据（腾讯/新浪/akshare 三重来源）
✅ 一阳穿三线信号修复（原错误赋值为多头排列）
✅ 全市场股票池扩展（~300只内置 + 动态获取5000+）
✅ 周日共振实现（日线+周线KDJ共振）
✅ 上升均线/年线筛选修复
✅ server.py 死代码清除
✅ 路径硬编码修复（桌面路径）
✅ 个股分析接口（含K线绘图）
✅ 情绪监控（周日共振计算）

使用方法:
  python start.py          启动服务（默认端口8765）
  python start.py --port 9000  指定端口
  python start.py --check  仅检查环境依赖
"""

import os
import sys
import argparse

# 项目根目录
_root = os.path.dirname(os.path.abspath(__file__))
_src = os.path.join(_root, "src")

if _src not in sys.path:
    sys.path.insert(0, _src)

# ==================== 依赖检查 ====================

def check_deps():
    """检查并安装依赖"""
    required = {
        "fastapi": "fastapi",
        "uvicorn": "uvicorn[standard]",
        "requests": "requests",
        "pydantic": "pydantic",
    }
    optional = {
        "akshare": "akshare",   # 用于真实历史K线（备用方案）
    }

    missing_required = []
    missing_optional = []

    for pkg, install_name in required.items():
        try:
            __import__(pkg)
        except ImportError:
            missing_required.append(install_name)

    for pkg, install_name in optional.items():
        try:
            __import__(pkg)
        except ImportError:
            missing_optional.append(install_name)

    if missing_required:
        print(f"❌ 缺少必须依赖: {', '.join(missing_required)}")
        print(f"   请运行: pip install {' '.join(missing_required)}")
        return False

    if missing_optional:
        print(f"⚠️  可选依赖未安装（历史K线的第三方备用方案）: {', '.join(missing_optional)}")
        print(f"   如需更稳定的历史K线，可运行: pip install {' '.join(missing_optional)}")
    else:
        print(f"✅ 全部依赖已安装（含 akshare 历史K线支持）")

    return True


def print_banner():
    banner = """
╔══════════════════════════════════════════════════════════╗
║          👑 王炸智能选股系统 v2.0                          ║
║          基于刘昌松技术分析体系                             ║
╠══════════════════════════════════════════════════════════╣
║  核心功能：                                                ║
║  ✅ 双金信号（KDJ+MACD金叉零轴上）                         ║
║  ✅ 一阳穿三线（已修复赋值错误）                            ║
║  ✅ N字结构 / 强势N字                                      ║
║  ✅ 周日共振（日线+周线KDJ共振）                           ║
║  ✅ 多头排列 / 60日线 / 年线战法                           ║
║  ✅ 真实历史K线（腾讯/新浪/akshare三重保障）               ║
║  ✅ 全市场扫描（300+内置 + 动态5000+）                     ║
╚══════════════════════════════════════════════════════════╝
"""
    print(banner)


# ==================== 主函数 ====================

def main():
    parser = argparse.ArgumentParser(description='王炸智能选股系统启动器')
    parser.add_argument('--port', type=int, default=8765, help='服务端口 (默认: 8765)')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='监听地址 (默认: 0.0.0.0)')
    parser.add_argument('--check', action='store_true', help='仅检查依赖，不启动服务')
    parser.add_argument('--reload', action='store_true', help='开发模式（文件变化自动重启）')
    args = parser.parse_args()

    print_banner()

    print("🔍 检查依赖...")
    if not check_deps():
        sys.exit(1)
    print()

    if args.check:
        print("✅ 环境检查完成")
        return

    # 启动服务
    print(f"🚀 启动服务...")
    print(f"   Web界面:   http://localhost:{args.port}")
    print(f"   API文档:   http://localhost:{args.port}/docs")
    print(f"   API信息:   http://localhost:{args.port}/api/info")
    print(f"   健康检查:  http://localhost:{args.port}/health")
    print(f"   数据源:    http://localhost:{args.port}/datasource/status")
    print(f"")
    print(f"   示例接口:")
    print(f"   curl http://localhost:{args.port}/quote/002459")
    print(f"   curl http://localhost:{args.port}/analyze/300750")
    print(f"   curl -X POST http://localhost:{args.port}/scan/double-gold")
    print(f"")
    print(f"   按 Ctrl+C 停止服务\n")

    import uvicorn
    from api.server import app

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info"
    )


if __name__ == "__main__":
    main()
