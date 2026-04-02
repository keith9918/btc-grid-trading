"""
仓位管理器 - 控制仓位和资金
"""

from decimal import Decimal
from typing import Dict, Tuple, Optional
from loguru import logger

from ..config import get_settings
from ..exchange.binance_client import BinanceClient


class PositionManager:
    """仓位管理器"""

    def __init__(self, exchange: BinanceClient):
        self.settings = get_settings()
        self.exchange = exchange

        # 余额
        self.btc_balance: Decimal = Decimal("0")
        self.btc_locked: Decimal = Decimal("0")
        self.usdt_balance: Decimal = Decimal("0")
        self.usdt_locked: Decimal = Decimal("0")

        # 统计
        self.total_buy_value: Decimal = Decimal("0")
        self.total_buy_quantity: Decimal = Decimal("0")

    async def sync_balances(self):
        """同步账户余额"""
        try:
            balances = await self.exchange.get_balance()

            self.btc_balance = balances["BTC"]["free"]
            self.btc_locked = balances["BTC"]["used"]
            self.usdt_balance = balances["USDT"]["free"]
            self.usdt_locked = balances["USDT"]["used"]

            logger.debug(
                f"Balances synced: BTC={self.btc_total}, USDT={self.usdt_total}"
            )

        except Exception as e:
            logger.error(f"Failed to sync balances: {e}")
            raise

    @property
    def btc_total(self) -> Decimal:
        return self.btc_balance + self.btc_locked

    @property
    def usdt_total(self) -> Decimal:
        return self.usdt_balance + self.usdt_locked

    def get_btc_ratio(self, btc_price: Decimal) -> Decimal:
        """
        计算BTC仓位占比
        ratio = (btc_total * btc_price) / total_value
        """
        btc_value = self.btc_total * btc_price
        total_value = btc_value + self.usdt_total

        if total_value == 0:
            return Decimal("0")

        return btc_value / total_value

    def get_total_value(self, btc_price: Decimal) -> Decimal:
        """获取总资产价值（USDT计价）"""
        btc_value = self.btc_total * btc_price
        return btc_value + self.usdt_total

    def can_buy(self, amount_usdt: Decimal, btc_price: Decimal) -> Tuple[bool, str]:
        """
        检查是否可以买入
        条件1: USDT余额充足
        条件2: 买入后BTC仓位不超过MAX_BTC_RATIO
        """
        # 检查USDT余额
        available_usdt = self.usdt_balance - self.settings.MIN_USDT_RESERVE
        if amount_usdt > available_usdt:
            return False, f"Insufficient USDT: need {amount_usdt}, available {available_usdt}"

        # 模拟买入后的仓位比例
        btc_to_buy = amount_usdt / btc_price
        new_btc_total = self.btc_total + btc_to_buy
        new_btc_value = new_btc_total * btc_price
        new_usdt_total = self.usdt_total - amount_usdt
        new_total_value = new_btc_value + new_usdt_total

        if new_total_value == 0:
            return False, "Total value would be zero"

        new_ratio = new_btc_value / new_total_value

        if new_ratio > self.settings.MAX_BTC_RATIO:
            return False, f"BTC ratio would exceed {self.settings.MAX_BTC_RATIO}: {new_ratio:.4f}"

        return True, ""

    def get_max_buy_levels(self, btc_price: Decimal) -> int:
        """
        计算当前可以挂的最大买单层数
        考虑资金和仓位限制
        """
        # 按资金计算
        available_usdt = self.usdt_balance - self.settings.MIN_USDT_RESERVE
        if available_usdt <= 0:
            return 0

        max_by_usdt = int(available_usdt / self.settings.GRID_AMOUNT_USDT)

        # 按仓位比例计算
        current_ratio = self.get_btc_ratio(btc_price)
        remaining_ratio = self.settings.MAX_BTC_RATIO - current_ratio

        if remaining_ratio <= 0:
            return 0

        total_value = self.get_total_value(btc_price)
        max_btc_value = total_value * remaining_ratio
        max_by_ratio = int(max_btc_value / self.settings.GRID_AMOUNT_USDT)

        return min(max_by_usdt, max_by_ratio, self.settings.MAX_GRID_LEVELS)

    def get_available_usdt(self) -> Decimal:
        """获取可用USDT（扣除保留金额）"""
        return max(Decimal("0"), self.usdt_balance - self.settings.MIN_USDT_RESERVE)

    def update_on_buy(self, price: Decimal, quantity: Decimal):
        """买入后更新统计"""
        cost = price * quantity
        self.total_buy_value += cost
        self.total_buy_quantity += quantity

    def update_on_sell(self, quantity: Decimal):
        """卖出后更新统计"""
        if self.total_buy_quantity > 0:
            avg_price = self.total_buy_value / self.total_buy_quantity
            self.total_buy_value -= avg_price * quantity
            self.total_buy_quantity -= quantity

            if self.total_buy_quantity < 0:
                self.total_buy_quantity = Decimal("0")
                self.total_buy_value = Decimal("0")

    def get_avg_buy_price(self) -> Optional[Decimal]:
        """获取平均买入价"""
        if self.total_buy_quantity > 0:
            return self.total_buy_value / self.total_buy_quantity
        return None

    def get_unrealized_pnl(self, current_price: Decimal) -> Decimal:
        """计算未实现盈亏"""
        if self.total_buy_quantity <= 0:
            return Decimal("0")

        current_value = self.total_buy_quantity * current_price
        return current_value - self.total_buy_value

    def get_position_info(self, btc_price: Decimal) -> Dict:
        """获取仓位信息"""
        btc_value = self.btc_total * btc_price
        total_value = btc_value + self.usdt_total
        btc_ratio = self.get_btc_ratio(btc_price)
        avg_buy_price = self.get_avg_buy_price()
        unrealized_pnl = self.get_unrealized_pnl(btc_price)

        unrealized_pnl_percent = Decimal("0")
        if self.total_buy_value > 0:
            unrealized_pnl_percent = (unrealized_pnl / self.total_buy_value) * 100

        return {
            "btc_balance": float(self.btc_balance),
            "btc_locked": float(self.btc_locked),
            "btc_total": float(self.btc_total),
            "usdt_balance": float(self.usdt_balance),
            "usdt_locked": float(self.usdt_locked),
            "usdt_total": float(self.usdt_total),
            "btc_value_usdt": float(btc_value),
            "total_value_usdt": float(total_value),
            "btc_ratio": float(btc_ratio),
            "avg_buy_price": float(avg_buy_price) if avg_buy_price else None,
            "current_price": float(btc_price),
            "unrealized_pnl": float(unrealized_pnl),
            "unrealized_pnl_percent": float(unrealized_pnl_percent),
        }

    def reset_statistics(self):
        """重置统计数据"""
        self.total_buy_value = Decimal("0")
        self.total_buy_quantity = Decimal("0")
