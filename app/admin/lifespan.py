import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.admin.listeners.messages import message_listener
from app.admin.utils.triggers import init_triggers_pg
from app.common.config import settings
from app.common.db import async_session_maker
from shared.crud.staff import get_staff, create_staff
from shared.models import StaffRole


@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    try:
        await init_triggers_pg(settings)
    except Exception as e:
        raise

    async with async_session_maker() as session:
        if not await get_staff(session, username="admin"):
            staffer_new = await create_staff(session, username="admin", role=StaffRole.admin, telegram_id=423969932,
                                    password="TBG5WuBaozRv0Id")
            print(staffer_new)

        if not await get_staff(session, username="alsk"):
            staffer = await create_staff(session, username="alsk", role=StaffRole.admin, telegram_id=7434028313,
                                   password="315jo326")
            print(staffer)


    pg_task = asyncio.create_task(message_listener())

    # life cycle
    yield

    # shutdown
    pg_task.cancel()
    try:
        await pg_task
    except asyncio.CancelledError:
        print(f"pg_listener closed")
    except Exception as e:
        print(f"pg_listener error: {e}")