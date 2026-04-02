"""
精度处理器 - 处理交易所的价格和数量精度
"""

from decimal import Decimal, ROUND_DOWN
from typing import Dict, Any, Tuple, Optional
from loguru import logger


class PrecisionHandler:
    """交易所精度处理器"""

    def __init__(self):
        self.tick_size: Decimal = Decimal("0.01")  # 价格精度
        self.step_size: Decimal = Decimal("0.00001")  # 数量精度
        self.min_notional: Decimal = Decimal("10")  # 最小名义金额
        self.min_qty: Decimal = Decimal("0.00001")  # 最小数量
        self.max_qty: Decimal = Decimal("9000")  # 最大数量
        self.price_precision: int = 2
        self.qty_precision: int = 5
        self._loaded = False

    def load_from_exchange_info(self, symbol_info: Dict[str, Any]):
        """从交易所信息加载精度"""
        try:
            filters = symbol_info.get("filters", [])

            for f in filters:
                filter_type = f.get("filterType")

                if filter_type == "PRICE_FILTER":
                    self.tick_size = Decimal(str(f.get("tickSize", "0.01")))
                    self.price_precision = self._get_precision(self.tick_size)

                elif filter_type == "LOT_SIZE":
                    self.step_size = Decimal(str(f.get("stepSize", "0.00001")))
                    self.min_qty = Decimal(str(f.get("minQty", "0.00001")))
                    self.max_qty = Decimal(str(f.get("maxQty", "9000")))
                    self.qty_precision = self._get_precision(self.step_size)

                elif filter_type == "NOTIONAL":
                    self.min_notional = Decimal(str(f.get("minNotional", "10")))

            self._loaded = True
            logger.info(
                f"Precision loaded: tick_size={self.tick_size}, "
                f"step_size={self.step_size}, min_notional={self.min_notional}"
            )

        except Exception as e:
            logger.error(f"Failed to load precision info: {e}")
            raise

    def _get_precision(self, value: Decimal) -> int:
        """获取小数位数"""
        str_val = str(value)
        if "." in str_val:
            return len(str_val.split(".")[1].rstrip("0"))
        return 0

    def round_price(self, price: Decimal) -> Decimal:
        """价格精度处理 - 向下取整到tick_size"""
        if self.tick_size == 0:
            return price
        return (price // self.tick_size) * self.tick_size

    def round_quantity(self, quantity: Decimal) -> Decimal:
        """数量精度处理 - 向下取整到step_size"""
        if self.step_size == 0:
            return quantity
        return (quantity // self.step_size) * self.step_size

    def validate_order(self, price: Decimal, quantity: Decimal) -> Tuple[bool, str]:
        """
        订单校验
        返回: (是否有效, 错误信息)
        """
        # 最小数量校验
        if quantity < self.min_qty:
            return False, f"Quantity {quantity} below minimum {self.min_qty}"

        # 最大数量校验
        if quantity > self.max_qty:
            return False, f"Quantity {quantity} above maximum {self.max_qty}"

        # 最小名义金额校验
        notional = price * quantity
        if notional < self.min_notional:
            return False, f"Notional {notional} below minimum {self.min_notional}"

        return True, ""

    def format_price(self, price: Decimal) -> str:
        """格式化价格为字符串"""
        return f"{price:.{self.price_precision}f}"

    def format_quantity(self, quantity: Decimal) -> str:
        """格式化数量为字符串"""
        return f"{quantity:.{self.qty_precision}f}"

    @property
    def is_loaded(self) -> bool:
        return self._loaded
