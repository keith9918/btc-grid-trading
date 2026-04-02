"""
风控模块 - 控制交易风险
"""

from decimal import Decimal
from typing import Tuple, Dict
from loguru import logger

from ..config import get_settings
from .position_manager import PositionManager


class RiskController:
    """风控模块"""

    def __init__(self, position_manager: PositionManager):
        self.settings = get_settings()
        self.position = position_manager
        self.current_levels: int = 0
        self.max_levels: int = self.settings.MAX_GRID_LEVELS
        self.is_trading_enabled: bool = True

    def check_buy_allowed(self, btc_price: Decimal) -> Tuple[bool, str]:
        """
        综合检查是否允许买入
        返回: (是否允许, 原因)
        """
        # 检查1: 交易是否启用
        if not self.is_trading_enabled:
            return False, "Trading is disabled"

        # 检查2: 层数限制
        if self.current_levels >= self.max_levels:
            return False, f"Max grid levels reached: {self.current_levels}/{self.max_levels}"

        # 检查3: 仓位限制
        can_buy, reason = self.position.can_buy(
            self.settings.GRID_AMOUNT_USDT, btc_price
        )
        if not can_buy:
            return False, reason

        # 检查4: 可用层数
        max_allowed = self.position.get_max_buy_levels(btc_price)
        if max_allowed <= self.current_levels:
            return False, f"Position limit reached, max allowed levels: {max_allowed}"

        return True, "OK"

    def check_sell_allowed(self, grid_level: int) -> Tuple[bool, str]:
        """检查是否允许卖出"""
        if not self.is_trading_enabled:
            return False, "Trading is disabled"

        return True, "OK"

    def update_level_count(self, delta: int):
        """更新当前层数"""
        self.current_levels = max(0, self.current_levels + delta)
        logger.debug(f"Level count updated: {self.current_levels}")

    def set_level_count(self, count: int):
        """设置当前层数"""
        self.current_levels = max(0, count)

    def get_risk_status(self, btc_price: Decimal) -> Dict:
        """获取当前风控状态"""
        btc_ratio = self.position.get_btc_ratio(btc_price)
        max_allowed_levels = self.position.get_max_buy_levels(btc_price)
        available_usdt = self.position.get_available_usdt()

        ratio_usage = Decimal("0")
        if self.settings.MAX_BTC_RATIO > 0:
            ratio_usage = btc_ratio / self.settings.MAX_BTC_RATIO

        return {
            "is_trading_enabled": self.is_trading_enabled,
            "current_levels": self.current_levels,
            "max_levels": self.max_levels,
            "btc_ratio": float(btc_ratio),
            "max_btc_ratio": float(self.settings.MAX_BTC_RATIO),
            "ratio_usage": float(ratio_usage),
            "available_levels": max(0, max_allowed_levels - self.current_levels),
            "usdt_available": float(available_usdt),
        }

    def emergency_stop(self, reason: str):
        """紧急停止交易"""
        self.is_trading_enabled = False
        logger.warning(f"Emergency stop triggered: {reason}")

    def resume_trading(self):
        """恢复交易"""
        self.is_trading_enabled = True
        logger.info("Trading resumed")

    def reset(self):
        """重置风控状态"""
        self.current_levels = 0
        self.is_trading_enabled = True
