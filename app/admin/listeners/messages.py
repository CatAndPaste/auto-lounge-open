import asyncio
import json

import asyncpg

from app.admin.routes.websockets import manager
from app.common.config import settings


async def message_listener() -> None:
    conn = await asyncpg.connect(
        user=settings.postgres_user,
        password=settings.postgres_password,
        database=settings.postgres_db,
        host=settings.postgres_host,
        port=settings.postgres_port,
    )

    async def _handler(_, pid, channel, payload: str):
        try:
            data = json.loads(payload)
            key = data.pop("conv_key")
        except Exception:
            return
        await manager.broadcast(key, data)
        await manager.broadcast("messages", {"refresh": True})

    await conn.add_listener("new_message", _handler)
    await conn.add_listener("message_update", _handler)
    print("LISTEN new_message — started")

    try:
        await asyncio.Event().wait()
    finally:
        await conn.remove_listener("new_message", _handler)
        await conn.close()
        print("LISTEN new_message — stopped")