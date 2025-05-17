from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.schemas.car import CarCreate, CarUpdate
from app.crud.car import (
    create_car,
    get_car_by_id,
    get_cars_by_user_id,
    get_cars,
    update_car,
    delete_car
)

router = APIRouter(
    prefix="/cars",
    tags=["Cars"],
)

# Создание машины
@router.post("/", response_model=CarCreate)
async def create_new_car(car: CarCreate, db: AsyncSession = Depends(get_async_session)):
    return await create_car(db, car)

# Получение машины по ID
@router.get("/{car_id}", response_model=CarCreate)
async def read_car(car_id: int, db: AsyncSession = Depends(get_async_session)):
    car = await get_car_by_id(db, car_id)
    if not car:
        raise HTTPException(status_code=404, detail="Car not found")
    return car

# Получение всех машин пользователя
@router.get("/user/{user_id}", response_model=list[CarCreate])
async def read_cars_by_user_id(user_id: int, db: AsyncSession = Depends(get_async_session)):
    return await get_cars_by_user_id(db, user_id)

# Получение всех машин (пагинация)
@router.get("/", response_model=list[CarCreate])
async def read_cars(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_async_session)):
    return await get_cars(db, skip=skip, limit=limit)

# Обновление машины
@router.put("/{car_id}", response_model=CarCreate)
async def update_existing_car(car_id: int, car_data: CarUpdate, db: AsyncSession = Depends(get_async_session)):
    car = await update_car(db, car_id, car_data)
    if not car:
        raise HTTPException(status_code=404, detail="Car not found")
    return car

# Удаление машины
@router.delete("/{car_id}")
async def delete_existing_car(car_id: int, db: AsyncSession = Depends(get_async_session)):
    success = await delete_car(db, car_id)
    if not success:
        raise HTTPException(status_code=404, detail="Car not found")
    return {"detail": "Car deleted successfully"}