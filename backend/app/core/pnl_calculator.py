"""
盈亏计算器
"""

from decimal import Decimal
from typing import Dict, List, Optional
from datetime import datetime, date
from loguru import logger


class PnLCalculator:
    """盈亏计算器"""

    def __init__(self):
        self.fee_rate = Decimal("0.001")  # 0.1% maker fee

        # 累计统计
        self.total_realized_pnl: Decimal = Decimal("0")
        self.total_commission: Decimal = Decimal("0")
        self.completed_grids: int = 0
        self.total_buy_value: Decimal = Decimal("0")
        self.total_sell_value: Decimal = Decimal("0")

    def calculate_single_grid_profit(
        self,
        buy_price: Decimal,
        sell_price: Decimal,
        quantity: Decimal,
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

        buy_fee = buy_value * self.fee_rate
        sell_fee = sell_value * self.fee_rate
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

    def record_grid_completion(
        self,
        buy_price: Decimal,
        sell_price: Decimal,
        quantity: Decimal,
    ) -> Dict[str, Decimal]:
        """记录网格完成（卖出成交）"""
        profit_info = self.calculate_single_grid_profit(buy_price, sell_price, quantity)

        self.total_realized_pnl += profit_info["net_profit"]
        self.total_commission += profit_info["total_fee"]
        self.total_buy_value += profit_info["buy_value"]
        self.total_sell_value += profit_info["sell_value"]
        self.completed_grids += 1

        logger.info(
            f"Grid completed: profit={profit_info['net_profit']:.4f} USDT, "
            f"total_pnl={self.total_realized_pnl:.4f} USDT"
        )

        return profit_info

    def calculate_unrealized_pnl(
        self,
        holdings: List[Dict],
        current_price: Decimal,
    ) -> Decimal:
        """
        计算未实现盈亏
        holdings: [{"buy_price": Decimal, "quantity": Decimal}, ...]
        """
        unrealized_pnl = Decimal("0")

        for holding in holdings:
            buy_price = holding["buy_price"]
            quantity = holding["quantity"]

            current_value = current_price * quantity
            cost = buy_price * quantity

            # 扣除预估卖出手续费
            estimated_sell_fee = current_value * self.fee_rate

            unrealized_pnl += current_value - cost - estimated_sell_fee

        return unrealized_pnl

    def get_summary(self, unrealized_pnl: Decimal = Decimal("0")) -> Dict:
        """获取盈亏汇总"""
        grid_profit = self.total_sell_value - self.total_buy_value
        net_pnl = self.total_realized_pnl + unrealized_pnl

        return {
            "total_buy_value": float(self.total_buy_value),
            "total_sell_value": float(self.total_sell_value),
            "total_commission": float(self.total_commission),
            "realized_pnl": float(self.total_realized_pnl),
            "unrealized_pnl": float(unrealized_pnl),
            "net_pnl": float(net_pnl),
            "grid_profit": float(grid_profit),
            "trade_count": self.completed_grids * 2,  # 买+卖
            "completed_grids": self.completed_grids,
            "win_rate": 1.0 if self.completed_grids > 0 else 0.0,
        }

    def get_avg_profit_per_grid(self) -> Decimal:
        """获取平均每格利润"""
        if self.completed_grids > 0:
            return self.total_realized_pnl / self.completed_grids
        return Decimal("0")

    def reset(self):
        """重置统计"""
        self.total_realized_pnl = Decimal("0")
        self.total_commission = Decimal("0")
        self.completed_grids = 0
        self.total_buy_value = Decimal("0")
        self.total_sell_value = Decimal("0")
