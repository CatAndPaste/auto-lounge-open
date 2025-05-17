import os
import textwrap
from pathlib import Path

from aiogram import types
from aiogram.enums import ParseMode
from aiohttp import web

from collections import defaultdict

from aiohttp import web
from sqlalchemy import select

from bot.config import settings
from bot.db import async_session_maker
from bot.loader import bot, logger
from shared.crud.message import get_message
from shared.models import OfferItem, User, Offer, Message, FileType

routes = web.RouteTableDef()


@routes.post("/admin/send_catalog/{msg_id}")
async def send_catalog(request: web.Request) -> web.Response:
    msg_id = int(request.match_info["msg_id"])

    async with async_session_maker() as s:
        q = (
            select(OfferItem, User.telegram_id)
            .join(Offer, OfferItem.offer_id == Offer.id)
            .join(Message, Offer.message_id == Message.id)
            .join(User, User.id == Message.user_id)
            .where(Message.id == msg_id)
            .order_by(OfferItem.title, OfferItem.price)
        )
        rows = await s.execute(q)

        items = []
        tg_id = None
        for it, _tg in rows:
            items.append(it)
            tg_id = _tg

        msg = await get_message(s, message_id=msg_id)
        offer_id = msg.catalog.id
        print(f"catalog id for msg_id {msg_id} is {offer_id}")

    if not items:
        return web.json_response({"status": "error", "detail": "offer empty"}, status=404)

    text = "*Менеджер отправил вам каталог с предложением*"

    try:
        kb = [
            [
                {
                    "text": "📦 Показать каталог",
                    "web_app": {"url": f"https://{settings.bot_webhook_host}/webapp/offer/{offer_id}"}
                }
            ]
        ]
        await bot.send_message(chat_id=tg_id, text=text, parse_mode="Markdown",
                               reply_markup={"inline_keyboard": kb})
    except Exception as e:
        logger.exception("telegram error")
        return web.json_response({"status": "error", "detail": str(e)}, status=500)

    return web.json_response({"status": "ok"})


@routes.post("/admin/send_message")
async def admin_send_message(request: web.Request) -> web.Response:
    data = await request.json()
    user_id = data.get("user_id")
    text = data.get("text")
    use_markdown = data.get("use_markdown") or False

    if not user_id or not text:
        return web.json_response({"error": "недостаточно данных (user_id, text)"}, status=400)

    try:
        if use_markdown:
            formatting = ParseMode.MARKDOWN
        else:
            formatting = ParseMode.HTML
        await bot.send_message(chat_id=int(user_id), text=text, parse_mode=formatting)
    except Exception as e:
        logger.error(f"Ошибка при отправке сообщения: {e}")
        return web.json_response({"status": "error", "detail": str(e)}, status=500)

    return web.json_response({"status": "ok"})

MEDIA_ROOT = Path("/app/media")


@routes.post("/admin/send_media")
async def admin_send_media(request: web.Request) -> web.Response:
    data = await request.json()

    tg_id = data.get("user_id")
    file_path = MEDIA_ROOT / data.get("file_path")
    ftype = data.get("file_type")
    caption = data.get("caption") or None
    use_md = bool(data.get("parse_md"))

    if not all([tg_id, file_path, ftype]):
        return web.json_response({"error": "missing fields"}, status=400)

    try:
        io_file = types.FSInputFile(file_path)

        if ftype == FileType.image.value:
            await bot.send_photo(
                tg_id, io_file,
                caption=caption,
                parse_mode=ParseMode.MARKDOWN if use_md else None
            )
        else:
            await bot.send_document(
                tg_id, io_file,
                caption=caption,
                parse_mode=ParseMode.MARKDOWN if use_md else None
            )

    except Exception as e:
        logger.error("telegram send_media error: %s", e)
        return web.json_response({"status": "error", "detail": str(e)}, status=500)

    return web.json_response({"status": "ok"})
