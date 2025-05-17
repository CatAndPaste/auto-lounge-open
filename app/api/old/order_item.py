from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.schemas.order_item import OrderItemCreate, OrderItemUpdate
from app.crud.order_item import (
    create_order_item,
    get_order_item_by_id,
    get_order_items_by_order_id,
    get_order_items,
    update_order_item,
    delete_order_item
)

router = APIRouter(
    prefix="/order-items",
    tags=["OrderItems"],
)

# Создание позиции в заказе
@router.post("/", response_model=OrderItemCreate)
async def create_new_order_item(item: OrderItemCreate, db: AsyncSession = Depends(get_async_session)):
    return await create_order_item(db, item)

# Получение позиции заказа по ID
@router.get("/{item_id}", response_model=OrderItemCreate)
async def read_order_item(item_id: int, db: AsyncSession = Depends(get_async_session)):
    item = await get_order_item_by_id(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Order item not found")
    return item

# Получение всех позиций по заказу
@router.get("/order/{order_id}", response_model=list[OrderItemCreate])
async def read_order_items_by_order_id(order_id: int, db: AsyncSession = Depends(get_async_session)):
    return await get_order_items_by_order_id(db, order_id)

# Получение всех позиций всех заказов (пагинация)
@router.get("/", response_model=list[OrderItemCreate])
async def read_order_items(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_async_session)):
    return await get_order_items(db, skip=skip, limit=limit)

# Обновление позиции в заказе
@router.put("/{item_id}", response_model=OrderItemCreate)
async def update_existing_order_item(item_id: int, item_data: OrderItemUpdate, db: AsyncSession = Depends(get_async_session)):
    item = await update_order_item(db, item_id, item_data)
    if not item:
        raise HTTPException(status_code=404, detail="Order item not found")
    return item

# Удаление позиции в заказе
@router.delete("/{item_id}")
async def delete_existing_order_item(item_id: int, db: AsyncSession = Depends(get_async_session)):
    success = await delete_order_item(db, item_id)
    if not success:
        raise HTTPException(status_code=404, detail="Order item not found")
    return {"detail": "Order item deleted successfully"}