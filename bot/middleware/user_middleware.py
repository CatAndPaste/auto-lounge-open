from aiogram import BaseMiddleware, types
from aiogram.types import Update
from sqlalchemy.ext.asyncio import AsyncSession

from bot.loader import logger
from shared.crud.user import get_or_create_user


class UserMiddleware(BaseMiddleware):
    """
    Gets user Telegram ID from update object, finds user in database or creates one,
    passes it to handler as user argument
    """
    async def __call__(self, handler, event: Update, data):
        # get tg_user to extract telegram_id
        tg_user = None
        if event.message:
            tg_user = event.message.from_user
        elif event.callback_query:
            tg_user = event.callback_query.from_user

        if not tg_user:
            logger.warning(f"No tg_user for event!")
            return await handler(event, data)

        # get or create user
        session: AsyncSession = data["session"]
        full_name = " ".join(
            filter(None, (
                tg_user.first_name,
                tg_user.last_name,
                f"(@{tg_user.username})" if tg_user.username else None
            ))
        ) or None
        user, _ = await get_or_create_user(
            session,
            telegram_id=tg_user.id,
            defaults={"full_name": full_name},
        )
        await session.commit()  # early commit
        data["user"] = user

        return await handler(event, data)
