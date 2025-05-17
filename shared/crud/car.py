from typing import Optional, Tuple
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models import Car


async def create_car(
    session: AsyncSession,
    *,
    user_id: int,
    vin: str,
    plate_number: Optional[str] = None,
    brand: Optional[str] = None,
    model: Optional[str] = None,
    year: Optional[int] = None,
    info: Optional[str] = None,
) -> Car:
    car = Car(
        user_id=user_id,
        vin=vin,
        plate_number=plate_number,
        brand=brand,
        model=model,
        year=year,
        info=info,
    )
    session.add(car)
    await session.commit()
    await session.refresh(car)
    return car


async def get_car(
    session: AsyncSession,
    *,
    car_id: Optional[int] = None,
    with_relations: bool = False
) -> Optional[Car]:
    q = select(Car)
    if car_id is not None:
        q = q.where(Car.id == car_id)
    else:
        return None

    if with_relations:
        q = q.options(
            selectinload(Car.user),
            selectinload(Car.requests),
        )

    result = await session.execute(q)
    return result.scalars().first()


async def update_car(
    session: AsyncSession,
    car: Car,
    **fields
) -> Tuple[Car, bool]:
    updated = False
    for name, val in fields.items():
        if hasattr(car, name) and getattr(car, name) != val:
            setattr(car, name, val)
            updated = True
    if updated:
        await session.commit()
    return car, updated


async def car_exists(session: AsyncSession, user_id: int, vin: str) -> bool:
    vin = vin.upper()
    q = select(func.count()).select_from(
        select(Car.id)
        .where(Car.user_id == user_id, Car.vin == vin)
        .subquery()
    )
    return bool(await session.scalar(q))
