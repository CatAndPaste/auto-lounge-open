from typing import Optional, Tuple
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models import Request


async def get_request(
    session: AsyncSession,
    *,
    request_id: Optional[int] = None,
    with_messages: bool = False
) -> Optional[Request]:
    q = select(Request)
    if request_id is not None:
        q = q.where(Request.id == request_id)
    else:
        return None

    if with_messages:
        q = q.options(
            selectinload(Request.user),
            selectinload(Request.car),
            selectinload(Request.orders),
            selectinload(Request.messages),
        )
    else:
        q = q.options(
            selectinload(Request.user),
            selectinload(Request.car),
            selectinload(Request.orders),
        )

    result = await session.execute(q)
    return result.scalars().first()


async def create_request(
    session: AsyncSession,
    *,
    user_id: int,
    description: str,
    car_id: int | None = None,
    source: str = "telegram",
    info: str | None = None,
    is_part_new: bool | None = True,
) -> Request:
    last = await session.scalar(
        select(Request)
        .where(Request.user_id == user_id)
        .order_by(Request.num.desc())
        .limit(1)
        .with_for_update()
    )
    next_num = (last.num if last else 0) + 1

    req = Request(
        user_id=user_id,
        num=next_num,
        description=description,
        car_id=car_id,
        source=source,
        info=info,
        is_part_new=is_part_new,
    )
    session.add(req)
    await session.commit()
    return req


async def update_request(
    session: AsyncSession,
    req: Request,
    **fields
) -> Tuple[Request, bool]:
    updated = False
    for name, val in fields.items():
        if hasattr(req, name) and getattr(req, name) != val:
            setattr(req, name, val)
            updated = True
    if updated:
        await session.commit()
    return req, updated
