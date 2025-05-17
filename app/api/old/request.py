from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.schemas.request import RequestCreate, RequestUpdate
from app.crud.request import (
    create_request,
    get_request_by_id,
    get_requests_by_user_id,
    get_requests,
    update_request,
    delete_request
)

router = APIRouter(
    prefix="/requests",
    tags=["Requests"],
)

# Создание заявки
@router.post("/", response_model=RequestCreate)
async def create_new_request(request: RequestCreate, db: AsyncSession = Depends(get_async_session)):
    return await create_request(db, request)

# Получение заявки по ID
@router.get("/{request_id}", response_model=RequestCreate)
async def read_request(request_id: int, db: AsyncSession = Depends(get_async_session)):
    request_obj = await get_request_by_id(db, request_id)
    if not request_obj:
        raise HTTPException(status_code=404, detail="Request not found")
    return request_obj

# Получение всех заявок пользователя
@router.get("/user/{user_id}", response_model=list[RequestCreate])
async def read_requests_by_user(user_id: int, db: AsyncSession = Depends(get_async_session)):
    return await get_requests_by_user_id(db, user_id)

# Получение всех заявок (пагинация)
@router.get("/", response_model=list[RequestCreate])
async def read_requests(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_async_session)):
    return await get_requests(db, skip=skip, limit=limit)

# Обновление заявки
@router.put("/{request_id}", response_model=RequestCreate)
async def update_existing_request(request_id: int, request_data: RequestUpdate, db: AsyncSession = Depends(get_async_session)):
    request_obj = await update_request(db, request_id, request_data)
    if not request_obj:
        raise HTTPException(status_code=404, detail="Request not found")
    return request_obj

# Удаление заявки
@router.delete("/{request_id}")
async def delete_existing_request(request_id: int, db: AsyncSession = Depends(get_async_session)):
    success = await delete_request(db, request_id)
    if not success:
        raise HTTPException(status_code=404, detail="Request not found")
    return {"detail": "Request deleted successfully"}