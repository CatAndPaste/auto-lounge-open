from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.schemas.order import OrderCreate, OrderUpdate
from app.crud.order import (
    create_order,
    get_order_by_id,
    get_orders_by_request_id,
    get_orders,
    update_order,
    delete_order
)

router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)

# Создание заказа
@router.post("/", response_model=OrderCreate)
async def create_new_order(order: OrderCreate, db: AsyncSession = Depends(get_async_session)):
    return await create_order(db, order)

# Получение заказа по ID
@router.get("/{order_id}", response_model=OrderCreate)
async def read_order(order_id: int, db: AsyncSession = Depends(get_async_session)):
    order = await get_order_by_id(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

# Получение всех заказов по заявке
@router.get("/request/{request_id}", response_model=list[OrderCreate])
async def read_orders_by_request(request_id: int, db: AsyncSession = Depends(get_async_session)):
    return await get_orders_by_request_id(db, request_id)

# Получение всех заказов (пагинация)
@router.get("/", response_model=list[OrderCreate])
async def read_orders(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_async_session)):
    return await get_orders(db, skip=skip, limit=limit)

# Обновление заказа
@router.put("/{order_id}", response_model=OrderCreate)
async def update_existing_order(order_id: int, order_data: OrderUpdate, db: AsyncSession = Depends(get_async_session)):
    order = await update_order(db, order_id, order_data)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

# Удаление заказа
@router.delete("/{order_id}")
async def delete_existing_order(order_id: int, db: AsyncSession = Depends(get_async_session)):
    success = await delete_order(db, order_id)
    if not success:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"detail": "Order deleted successfully"}