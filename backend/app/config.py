"""
配置管理模块
"""

from decimal import Decimal
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置"""

    # Binance API
    BINANCE_API_KEY: str = ""
    BINANCE_API_SECRET: str = ""
    BINANCE_BASE_URL: str = "https://api.binance.com"
    BINANCE_WS_URL: str = "wss://stream.binance.com:9443/ws"

    # 代理设置 (如果需要VPN/代理访问Binance)
    PROXY: str = ""  # 例如: http://127.0.0.1:7890

    # 交易参数
    SYMBOL: str = "BTCUSDT"
    GRID_AMOUNT_USDT: Decimal = Decimal("25")
    GRID_SPACING_PERCENT: Decimal = Decimal("0.003")
    MIN_GRID_SPACING_USDT: Decimal = Decimal("50")
    MAX_GRID_LEVELS: int = 12
    MAX_BTC_RATIO: Decimal = Decimal("0.6")
    ORDER_TIMEOUT_SECONDS: int = 30
    MIN_USDT_RESERVE: Decimal = Decimal("100")

    # 数据库
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/trading.db"

    # 服务器
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()
