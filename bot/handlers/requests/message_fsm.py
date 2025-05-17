from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Any, Dict, List

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from shared.crud.message import create_media_message, create_text_message
from shared.models import FileType, MessageDirection, User

router = Router(name="send_msg")

MEDIA_ROOT = Path("/app/media")
MEDIA_URL = f"https://{settings.bot_webhook_host}/media"


class SendMsgFSM(StatesGroup):
    wait = State()


async def _store_photo(bot, file_id: str) -> Dict[str, Any]:
    tg_file = await bot.get_file(file_id)
    suffix = Path(tg_file.file_path).suffix or ".jpg"
    local = MEDIA_ROOT / "chat_photos" / f"{file_id}{suffix}"
    local.parent.mkdir(parents=True, exist_ok=True)
    await bot.download_file(tg_file.file_path, destination=local)

    mime, _ = mimetypes.guess_type(local.name)

    return {
        "file_path": str(local.relative_to(MEDIA_ROOT)),
        "file_url":  f"{MEDIA_URL}/chat_photos/{local.name}",
        "name":      local.name,
        "mime":      mime or "application/octet-stream",
        "file_type": FileType.image,
        "size":      local.stat().st_size if local.exists() else None,
    }


def _goodbye() -> types.ReplyKeyboardRemove:
    return types.ReplyKeyboardRemove()


async def start_msg_fsm(
    msg: types.Message,
    state: FSMContext,
    **ctx_ids,           # req_id, order_id
):
    await state.clear()
    await state.update_data(**ctx_ids)

    kb = types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text="Отмена")]],
        resize_keyboard=True,
    )
    await msg.answer("✉️ Напишите сообщение (можно приложить фото)", reply_markup=kb)
    await state.set_state(SendMsgFSM.wait)


@router.message(SendMsgFSM.wait, F.text & ~F.text.casefold().in_(("отмена", "/cancel")))
async def got_text(
    msg: types.Message,
    state: FSMContext,
    session: AsyncSession,
    user:   User,
):
    ctx = await state.get_data()

    await create_text_message(
        session,
        user_id=user.id,
        request_id=ctx.get("req_id"),
        order_id=ctx.get("order_id"),
        text=msg.text,
        direction=MessageDirection.inc,
    )
    await msg.answer(
        "✅ Ваше сообщение отправлено.\n"
        "Если хотите, просто продолжайте писать в этом чате.",
        reply_markup=_goodbye(),
    )
    await state.clear()


@router.message(SendMsgFSM.wait, F.photo)
async def got_photo(
    msg: types.Message,
    state: FSMContext,
    session: AsyncSession,
    user:   User,
):
    ctx = await state.get_data()
    file_meta = await _store_photo(msg.bot, msg.photo[-1].file_id)

    await create_media_message(
        session,
        user_id=user.id,
        request_id=ctx.get("req_id"),
        order_id=ctx.get("order_id"),
        files=[file_meta],
        direction=MessageDirection.inc,
    )
    await msg.answer(
        "✅ Фото отправлено.\n"
        "Если хотите, добавьте ещё или напишите текст.",
        reply_markup=_goodbye(),
    )
    await state.clear()


@router.message(StateFilter(SendMsgFSM.wait), F.text.casefold().in_(("отмена", "/cancel")))
async def cancel(msg: types.Message, state: FSMContext):
    await state.clear()
    await msg.answer("🚫 Отменено.", reply_markup=_goodbye())


@router.message(StateFilter(SendMsgFSM.wait), F.text.startswith("/"))
async def any_slash(msg: types.Message, state: FSMContext):
    try:
        await msg.delete()
    except TelegramBadRequest:
        pass
    await cancel(msg, state)
