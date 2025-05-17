from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.schemas.user import UserCreate, UserUpdate
from app.crud.user import (
    create_user,
    get_user_by_id,
    get_user_by_telegram_id,
    get_users,
    update_user_by_telegram_id,
    delete_user
)

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)

# Создание пользователя
@router.post("/", response_model=UserCreate)
async def create_new_user(user: UserCreate, db: AsyncSession = Depends(get_async_session)):
    return await create_user(db, user)

# Получение пользователя по ID
@router.get("/{user_id}", response_model=UserCreate)
async def read_user(user_id: int, db: AsyncSession = Depends(get_async_session)):
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# Получение пользователя по Telegram ID
@router.get("/telegram/{telegram_id}", response_model=UserCreate)
async def read_user_by_telegram_id(telegram_id: str, db: AsyncSession = Depends(get_async_session)):
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# Получение списка всех пользователей
@router.get("/", response_model=list[UserCreate])
async def read_users(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_async_session)):
    return await get_users(db, skip=skip, limit=limit)

# Обновление пользователя
@router.put("/{user_id}", response_model=UserCreate)
async def update_existing_user(telegram_id: str, user_data: UserUpdate, db: AsyncSession = Depends(get_async_session)):
    user = await update_user_by_telegram_id(db, telegram_id, user_data)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# Удаление пользователя
@router.delete("/{user_id}")
async def delete_existing_user(user_id: int, db: AsyncSession = Depends(get_async_session)):
    success = await delete_user(db, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return {"detail": "User deleted successfully"}