from typing import Optional, Tuple
from sqlalchemy.orm import selectinload
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models import User


async def get_or_create_user(
    session: AsyncSession,
    *,
    telegram_id: int,
    defaults: dict
) -> Tuple[User, bool]:
    """
    Gets User by Telegram ID or creates one
    """
    user = await get_user(session, telegram_id=telegram_id)
    if user:
        return user, False
    user = User(telegram_id=telegram_id, **defaults)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user, True


async def get_user(
    session: AsyncSession,
    *,
    user_id: Optional[int] = None,
    telegram_id: Optional[int] = None,
    with_relations: bool = False
) -> Optional[User]:
    q = select(User)
    if user_id is not None:
        q = q.where(User.id == user_id)
    elif telegram_id is not None:
        q = q.where(User.telegram_id == telegram_id)
    else:
        return None

    if with_relations:
        q = q.options(
            selectinload(User.cars),
            selectinload(User.requests),
            selectinload(User.messages),
            selectinload(User.staff),
        )

    result = await session.execute(q)
    return result.scalars().first()


async def update_user(
    session: AsyncSession,
    user: User,
    **fields
) -> Tuple[User, bool]:
    updated = False
    for name, val in fields.items():
        if getattr(user, name) != val:
            setattr(user, name, val)
            updated = True
    if updated:
        await session.commit()
        await session.refresh(user)
    return user, updated
