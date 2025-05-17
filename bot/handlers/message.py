import mimetypes
from pathlib import Path

from aiogram import types, Router
from aiogram.filters import StateFilter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from shared.crud.message import (
    create_text_message,
    create_media_message,
)
from shared.models import (
    Message,
    MessageDirection,
    MessageType,
    MessageStatus,
    User, FileType,
)

from aiogram.types import ReactionTypeEmoji

MEDIA_ROOT = Path("/app/media")
MEDIA_PHOTO_DIR = MEDIA_ROOT / "photos"

router = Router()


async def _store_photo(bot, file_id: str) -> dict:
    file = await bot.get_file(file_id)

    suffix = Path(file.file_path).suffix or ".jpg"
    local: Path = MEDIA_PHOTO_DIR / f"{file_id}{suffix}"
    local.parent.mkdir(parents=True, exist_ok=True)

    await bot.download_file(file.file_path, destination=local)

    mime, _ = mimetypes.guess_type(local.name)
    return {
        "file_path": str(local.relative_to(MEDIA_ROOT)),
        "file_url":  f"https://{settings.bot_webhook_host}/media/{local.relative_to(MEDIA_ROOT)}",
        "name":      local.name,
        "mime":      mime or "application/octet-stream",
        "file_type": FileType.image,
        "size":      local.stat().st_size,
    }


async def _react_ok(message: types.Message) -> None:
    try:
        await message.bot.set_message_reaction(
            chat_id=message.chat.id,
            message_id=message.message_id,
            reaction=[ReactionTypeEmoji(emoji="👌")],
        )
    except Exception:
        await message.reply("👌")


@router.message(StateFilter(None))
async def generic_message(
    m: types.Message,
    user: User,
    session: AsyncSession,
):
    last = (
        await session.execute(
            select(Message.request_id, Message.order_id)
            .where(Message.user_id == user.id)
            .order_by(Message.created_at.desc())
            .limit(1)
        )
    ).first()
    has_history = last is not None
    req_id, ord_id = last or (None, None)

    if text := (m.text or m.caption):
        await create_text_message(
            session,
            user_id=user.id,
            request_id=req_id,
            order_id=ord_id,
            text=text,
            direction=MessageDirection.inc,
            status=MessageStatus.incoming,
        )

        if has_history:
            await _react_ok(m)
        else:
            await m.reply("✅ Сообщение отправлено. Менеджер скоро ответит!")

        return

    if m.photo:
        meta = await _store_photo(m.bot, m.photo[-1].file_id)
        await create_media_message(
            session,
            user_id=user.id,
            request_id=req_id,
            order_id=ord_id,
            files=[meta],
            direction=MessageDirection.inc,
            status=MessageStatus.incoming,
        )

        if has_history:
            await _react_ok(m)
        else:
            await m.reply("✅ Фото получено. Менеджер скоро ответит!")

        return

    await m.reply("Пока поддерживаются только текстовые сообщения и фотографии.")
