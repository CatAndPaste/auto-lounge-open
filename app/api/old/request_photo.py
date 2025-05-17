from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.schemas.request_photo import RequestPhotoCreate
from app.crud.request_photo import (
    create_request_photo,
    get_photos_by_request_id,
    delete_request_photo
)

router = APIRouter(
    prefix="/request-photos",
    tags=["RequestPhotos"],
)

# Создание фото для заявки
@router.post("/", response_model=RequestPhotoCreate)
async def create_new_request_photo(photo: RequestPhotoCreate, db: AsyncSession = Depends(get_async_session)):
    return await create_request_photo(db, photo)

# Получение всех фото по ID заявки
@router.get("/request/{request_id}", response_model=list[RequestPhotoCreate])
async def read_photos_by_request_id(request_id: int, db: AsyncSession = Depends(get_async_session)):
    return await get_photos_by_request_id(db, request_id)

# Удаление одного фото по ID
@router.delete("/{photo_id}")
async def delete_existing_photo(photo_id: int, db: AsyncSession = Depends(get_async_session)):
    success = await delete_request_photo(db, photo_id)
    if not success:
        raise HTTPException(status_code=404, detail="Photo not found")
    return {"detail": "Photo deleted successfully"}