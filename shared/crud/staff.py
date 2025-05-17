from typing import Optional
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from shared.models import Staff, StaffRole, User
from shared.crud.user import get_or_create_user
from passlib.hash import bcrypt


async def get_staff(
    session: AsyncSession,
    *,
    username: str,
    with_user: bool = True
) -> Optional[Staff]:
    """
    Gets Staff by username
    """
    q = select(Staff)
    q = q.where(Staff.username == username)

    if with_user:
        from sqlalchemy.orm import selectinload
        q = q.options(selectinload(Staff.user))

    result = await session.execute(q)
    return result.scalars().first()


async def create_staff(
    session: AsyncSession,
    *,
    username: str,
    role: StaffRole,
    telegram_id: int,
    password: str,
) -> Staff:
    """
    Creates Staff and linked User object
    """
    if await get_staff(session, username=username):
        raise ValueError(f"Staff with username '{username}' already exists")

    user = (await get_or_create_user(
        session,
        telegram_id=telegram_id,
        defaults={"full_name": username}
    ))[0]

    staff = Staff(username=username, role=role, user_id=user.id)
    staff.password = password
    session.add(staff)
    await session.commit()
    return staff


async def update_staff_password(
    session: AsyncSession,
    staff: Staff,
    new_password: str
):
    staff.password = new_password
    await session.commit()


async def delete_staff(
    session: AsyncSession,
    staff: Staff
):
    await session.execute(delete(Staff).where(Staff.id == staff.id))
    await session.commit()
