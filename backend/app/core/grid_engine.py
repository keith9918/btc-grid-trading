"""
网格计算引擎 - 核心算法模块
"""

from decimal import Decimal
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from loguru import logger

from ..config import get_settings
from ..exchange.precision import PrecisionHandler


@dataclass
class GridLevel:
    """网格层级"""
    level: int
    buy_price: Decimal
    sell_price: Decimal
    quantity: Decimal
    status: str = "empty"  # empty, buy_pending, holding, sell_pending
    buy_order_id: Optional[str] = None
    sell_order_id: Optional[str] = None
    filled_quantity: Decimal = field(default_factory=lambda: Decimal("0"))


class GridEngine:
    """网格计算引擎"""

    def __init__(self, precision: PrecisionHandler):
        self.settings = get_settings()
        self.precision = precision
        self.anchor_price: Optional[Decimal] = None
        self.grid_levels: List[GridLevel] = []
        self._initialized = False

    def calculate_grid_step(self, price: Decimal) -> Decimal:
        """
        计算动态网格间距
        grid_step = max(price * GRID_SPACING_PERCENT, MIN_GRID_SPACING_USDT)
        """
        dynamic_step = price * self.settings.GRID_SPACING_PERCENT
        min_step = self.settings.MIN_GRID_SPACING_USDT
        step = max(dynamic_step, min_step)
        return self.precision.round_price(step)

    def calculate_buy_quantity(self, price: Decimal) -> Decimal:
        """
        计算买入数量
        quantity = GRID_AMOUNT_USDT / price
        """
        raw_quantity = self.settings.GRID_AMOUNT_USDT / price
        return self.precision.round_quantity(raw_quantity)

    def initialize_grid(self, anchor_price: Decimal) -> List[GridLevel]:
        """
        初始化网格层级
        以锚点价格为基准，向下生成买入网格
        """
        self.anchor_price = anchor_price
        self.grid_levels = []

        grid_step = self.calculate_grid_step(anchor_price)
        logger.info(f"Initializing grid: anchor={anchor_price}, step={grid_step}")

        for i in range(1, self.settings.MAX_GRID_LEVELS + 1):
            # 买入价 = 锚点价 - i * grid_step
            buy_price = anchor_price - (grid_step * i)
            buy_price = self.precision.round_price(buy_price)

            # 卖出价 = 买入价 + grid_step
            sell_price = buy_price + grid_step
            sell_price = self.precision.round_price(sell_price)

            # 计算该价位的买入数量
            quantity = self.calculate_buy_quantity(buy_price)

            level = GridLevel(
                level=i,
                buy_price=buy_price,
                sell_price=sell_price,
                quantity=quantity,
                status="empty",
            )
            self.grid_levels.append(level)

            logger.debug(
                f"Grid level {i}: buy={buy_price}, sell={sell_price}, qty={quantity}"
            )

        self._initialized = True
        return self.grid_levels

    def get_level(self, level_num: int) -> Optional[GridLevel]:
        """获取指定层级"""
        if 1 <= level_num <= len(self.grid_levels):
            return self.grid_levels[level_num - 1]
        return None

    def get_next_buy_level(self, current_price: Decimal) -> Optional[GridLevel]:
        """
        获取下一个需要挂买单的层级
        条件: 状态为empty且价格接近
        """
        grid_step = self.calculate_grid_step(current_price)

        for level in self.grid_levels:
            if level.status == "empty":
                # 检查价格是否接近该层级（在2个网格间距内）
                price_distance = abs(current_price - level.buy_price)
                if price_distance <= grid_step * 2:
                    return level
        return None

    def get_levels_needing_buy_orders(self, current_price: Decimal) -> List[GridLevel]:
        """
        获取所有需要挂买单的层级
        """
        grid_step = self.calculate_grid_step(current_price)
        result = []

        for level in self.grid_levels:
            if level.status == "empty":
                price_distance = abs(current_price - level.buy_price)
                if price_distance <= grid_step * 3:
                    result.append(level)

        return result

    def get_levels_needing_sell_orders(self) -> List[GridLevel]:
        """
        获取所有需要挂卖单的层级（持仓但没有卖单）
        """
        return [l for l in self.grid_levels if l.status == "holding"]

    def get_active_levels(self) -> List[GridLevel]:
        """获取所有活跃层级（非empty）"""
        return [l for l in self.grid_levels if l.status != "empty"]

    def get_holding_levels(self) -> List[GridLevel]:
        """获取所有持仓层级"""
        return [l for l in self.grid_levels if l.status in ("holding", "sell_pending")]

    def update_level_status(
        self,
        level_num: int,
        status: str,
        order_id: Optional[str] = None,
        filled_quantity: Optional[Decimal] = None,
    ):
        """更新层级状态"""
        level = self.get_level(level_num)
        if not level:
            logger.warning(f"Level {level_num} not found")
            return

        old_status = level.status
        level.status = status

        if status == "buy_pending" and order_id:
            level.buy_order_id = order_id
        elif status == "sell_pending" and order_id:
            level.sell_order_id = order_id
        elif status == "holding" and filled_quantity:
            level.filled_quantity = filled_quantity
        elif status == "empty":
            level.buy_order_id = None
            level.sell_order_id = None
            level.filled_quantity = Decimal("0")

        logger.info(f"Level {level_num} status: {old_status} -> {status}")

    def on_buy_filled(self, level_num: int, filled_qty: Decimal, order_id: str):
        """
        买单成交回调
        更新层级状态为holding，准备挂卖单
        """
        level = self.get_level(level_num)
        if not level:
            return

        level.status = "holding"
        level.filled_quantity = filled_qty
        level.buy_order_id = order_id

        logger.info(
            f"Buy filled at level {level_num}: qty={filled_qty}, "
            f"ready to sell at {level.sell_price}"
        )

    def on_sell_filled(self, level_num: int):
        """
        卖单成交回调
        清空层级状态，可以重新挂买单
        """
        level = self.get_level(level_num)
        if not level:
            return

        level.status = "empty"
        level.buy_order_id = None
        level.sell_order_id = None
        level.filled_quantity = Decimal("0")

        logger.info(f"Sell filled at level {level_num}, level cleared")

    def calculate_grid_profit(
        self,
        buy_price: Decimal,
        sell_price: Decimal,
        quantity: Decimal,
        fee_rate: Decimal = Decimal("0.001"),
    ) -> Dict[str, Decimal]:
        """
        计算单格利润

        gross_profit = (sell_price - buy_price) * quantity
        buy_fee = buy_price * quantity * fee_rate
        sell_fee = sell_price * quantity * fee_rate
        net_profit = gross_profit - buy_fee - sell_fee
        """
        gross_profit = (sell_price - buy_price) * quantity
        buy_value = buy_price * quantity
        sell_value = sell_price * quantity

        buy_fee = buy_value * fee_rate
        sell_fee = sell_value * fee_rate
        total_fee = buy_fee + sell_fee

        net_profit = gross_profit - total_fee
        profit_rate = net_profit / buy_value if buy_value > 0 else Decimal("0")

        return {
            "gross_profit": gross_profit,
            "buy_fee": buy_fee,
            "sell_fee": sell_fee,
            "total_fee": total_fee,
            "net_profit": net_profit,
            "profit_rate": profit_rate,
            "buy_value": buy_value,
            "sell_value": sell_value,
        }

    def get_grid_summary(self) -> Dict[str, Any]:
        """获取网格状态摘要"""
        empty_count = sum(1 for l in self.grid_levels if l.status == "empty")
        buy_pending_count = sum(1 for l in self.grid_levels if l.status == "buy_pending")
        holding_count = sum(1 for l in self.grid_levels if l.status == "holding")
        sell_pending_count = sum(1 for l in self.grid_levels if l.status == "sell_pending")

        total_holding_value = sum(
            l.buy_price * l.filled_quantity
            for l in self.grid_levels
            if l.status in ("holding", "sell_pending")
        )

        return {
            "anchor_price": float(self.anchor_price) if self.anchor_price else None,
            "total_levels": len(self.grid_levels),
            "empty": empty_count,
            "buy_pending": buy_pending_count,
            "holding": holding_count,
            "sell_pending": sell_pending_count,
            "active_levels": buy_pending_count + holding_count + sell_pending_count,
            "total_holding_value": float(total_holding_value),
        }

    def reset(self):
        """重置网格"""
        self.anchor_price = None
        self.grid_levels = []
        self._initialized = False

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    @property
    def current_levels(self) -> int:
        """当前活跃层数"""
        return sum(1 for l in self.grid_levels if l.status != "empty")
