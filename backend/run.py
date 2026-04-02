#!/usr/bin/env python3
"""
BTC Grid Trading System - 启动脚本
"""

import os
import sys
import argparse
from pathlib import Path

import uvicorn


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description="BTC Grid Trading System")

    parser.add_argument(
        "--host",
        type=str,
        default=os.getenv("HOST", "0.0.0.0"),
        help="Server host (default: 0.0.0.0)",
    )

    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("PORT", 8000)),
        help="Server port (default: 8000)",
    )

    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development",
    )

    parser.add_argument(
        "--log-level",
        type=str,
        default=os.getenv("LOG_LEVEL", "INFO"),
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Log level (default: INFO)",
    )

    return parser.parse_args()


def create_directories():
    """创建必要的目录"""
    directories = ["data", "logs"]
    for dir_name in directories:
        Path(dir_name).mkdir(exist_ok=True)


def main():
    """主入口"""
    args = parse_args()

    # 创建必要目录
    create_directories()

    # 打印启动信息
    print("=" * 60)
    print("BTC Grid Trading System")
    print("=" * 60)
    print(f"Host: {args.host}")
    print(f"Port: {args.port}")
    print(f"Log Level: {args.log_level}")
    print(f"Auto-reload: {args.reload}")
    print("=" * 60)

    # 启动服务器
    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level.lower(),
        access_log=True,
    )


if __name__ == "__main__":
    main()
