from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.schemas.message import MessageCreate, MessageUpdate
from app.crud.message import (
    create_message,
    get_message_by_id,
    get_messages_by_user_id,
    get_messages_by_order_id,
    get_messages_by_request_id,
    update_message,
    delete_message
)

router = APIRouter(
    prefix="/messages",
    tags=["Messages"],
)

# Создание сообщения
@router.post("/", response_model=MessageCreate)
async def create_new_message(message: MessageCreate, db: AsyncSession = Depends(get_async_session)):
    return await create_message(db, message)

# Получение сообщения по ID
@router.get("/{message_id}", response_model=MessageCreate)
async def read_message(message_id: int, db: AsyncSession = Depends(get_async_session)):
    message = await get_message_by_id(db, message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return message

# Получение всех сообщений пользователя
@router.get("/user/{user_id}", response_model=list[MessageCreate])
async def read_messages_by_user(user_id: int, db: AsyncSession = Depends(get_async_session)):
    return await get_messages_by_user_id(db, user_id)

# Получение всех сообщений по заказу
@router.get("/order/{order_id}", response_model=list[MessageCreate])
async def read_messages_by_order(order_id: int, db: AsyncSession = Depends(get_async_session)):
    return await get_messages_by_order_id(db, order_id)

# Получение всех сообщений по заявке
@router.get("/request/{request_id}", response_model=list[MessageCreate])
async def read_messages_by_request(request_id: int, db: AsyncSession = Depends(get_async_session)):
    return await get_messages_by_request_id(db, request_id)

# Обновление сообщения
@router.put("/{message_id}", response_model=MessageCreate)
async def update_existing_message(message_id: int, message_data: MessageUpdate, db: AsyncSession = Depends(get_async_session)):
    message = await update_message(db, message_id, message_data)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return message

# Удаление сообщения
@router.delete("/{message_id}")
async def delete_existing_message(message_id: int, db: AsyncSession = Depends(get_async_session)):
    success = await delete_message(db, message_id)
    if not success:
        raise HTTPException(status_code=404, detail="Message not found")
    return {"detail": "Message deleted successfully"}