"""
订单管理API路由
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from loguru import logger

from ...models.schemas import OrderResponse
from ...services.trading_service import get_trading_service

router = APIRouter()


@router.get("/", response_model=List[OrderResponse])
async def get_orders(
    status: Optional[str] = Query(None, description="订单状态筛选"),
    side: Optional[str] = Query(None, description="买卖方向筛选"),
    grid_level: Optional[int] = Query(None, description="网格层级筛选"),
    limit: int = Query(50, ge=1, le=200, description="返回数量"),
):
    """获取订单列表"""
    service = await get_trading_service()

    if not service.order_manager:
        return []

    orders = service.order_manager.get_pending_orders()

    # 筛选
    if status:
        orders = [o for o in orders if o.get("status") == status]
    if side:
        orders = [o for o in orders if o.get("side") == side]
    if grid_level:
        orders = [o for o in orders if o.get("grid_level") == grid_level]

    # 转换为响应格式
    result = []
    for o in orders[:limit]:
        result.append(OrderResponse(
            order_id=o["order_id"],
            client_order_id=o.get("client_order_id"),
            symbol=service.settings.SYMBOL,
            side=o["side"],
            price=float(o["price"]),
            quantity=float(o["quantity"]),
            filled_quantity=0,
            status="OPEN",
            grid_level=o["grid_level"],
            created_at=o["created_at"],
        ))

    return result


@router.get("/open")
async def get_open_orders():
    """获取所有挂单"""
    service = await get_trading_service()

    if not service.order_manager:
        return []

    orders = service.order_manager.get_pending_orders()

    return [
        {
            "order_id": o["order_id"],
            "client_order_id": o.get("client_order_id"),
            "symbol": service.settings.SYMBOL,
            "side": o["side"],
            "price": float(o["price"]),
            "quantity": float(o["quantity"]),
            "filled_quantity": 0,
            "status": "OPEN",
            "grid_level": o["grid_level"],
            "created_at": o["created_at"].isoformat(),
        }
        for o in orders
    ]


@router.delete("/{order_id}")
async def cancel_order(order_id: str):
    """撤销单个订单"""
    service = await get_trading_service()

    if not service.order_manager:
        raise HTTPException(status_code=400, detail="Order manager not initialized")

    try:
        result = await service.order_manager.cancel_order(order_id)
        if result:
            return {"message": "Order canceled", "order_id": order_id}
        else:
            raise HTTPException(status_code=404, detail="Order not found")
    except Exception as e:
        logger.error(f"Failed to cancel order {order_id}: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/")
async def cancel_all_orders(side: Optional[str] = Query(None)):
    """撤销所有挂单"""
    service = await get_trading_service()

    if not service.order_manager:
        raise HTTPException(status_code=400, detail="Order manager not initialized")

    try:
        canceled = await service.order_manager.cancel_all_orders()
        return {
            "message": "Orders canceled",
            "canceled_count": canceled,
        }
    except Exception as e:
        logger.error(f"Failed to cancel all orders: {e}")
        raise HTTPException(status_code=500, detail=str(e))
