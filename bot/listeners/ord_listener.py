from __future__ import annotations

import asyncio, json, textwrap
from typing import Final, Callable

import asyncpg
from aiogram import types
from aiogram.exceptions import TelegramBadRequest
from sqlalchemy import select

from bot.config import settings
from bot.loader import bot, logger
from shared.models import Staff, User, RequestStatus, OrderStatus
from bot.db import async_session_maker


_NEW_REQ_CH = "new_request"
_REQ_UPD_CH = "request_status"
_NEW_ORD_CH = "new_order"
_ORD_UPD_CH = "order_status"


def _human_status(raw: str, *, kind: str) -> str:
    enum_cls = RequestStatus if kind == "req" else OrderStatus
    try:
        return enum_cls[raw].value
    except KeyError:
        return raw


async def _send_to_staff(text: str, url: str | None = None) -> None:
    async with async_session_maker() as s:
        tg_ids: list[int] = (
            await s.scalars(
                select(User.telegram_id)
                .join(Staff)
                .where(User.telegram_id.is_not(None))
                .distinct()
            )
        ).all()

    kb = None
    if url:
        kb = types.InlineKeyboardMarkup(
            inline_keyboard=[[types.InlineKeyboardButton(text="К обращению", url=url)]]
        )

    for uid in tg_ids:
        try:
            await bot.send_message(uid, text, reply_markup=kb)
        except TelegramBadRequest as e:
            logger.error("Can't notify staff %s: %s", uid, e)


async def _send_to_user(user_id: int, text: str) -> None:
    if user_id is None:
        return
    async with async_session_maker() as s:
        telegram_id = await s.scalar(
            select(User.telegram_id).where(User.id == user_id)
        )

    if not telegram_id:
        logger.warning("Telegram-id for user %s is empty, skip notify", user_id)
        return
    try:
        await bot.send_message(telegram_id, text)
    except TelegramBadRequest as e:
        logger.error("Can't notify user %s: %s", user_id, e)


async def order_listener(stop: asyncio.Event) -> None:
    pg = await asyncpg.connect(
        user=settings.postgres_user,
        password=settings.postgres_password,
        database=settings.postgres_db,
        host=settings.postgres_host,
        port=settings.postgres_port,
    )

    async def handler(_, __, channel: str, payload: str) -> None:
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            logger.warning("Listener payload error: %s", payload)
            return

        if channel == _NEW_REQ_CH:
            url = f"https://{settings.bot_webhook_host}/chat/{data['user_id']}/{data['id']}"
            txt = (
                f"‼️ *Новая заявка* №{data['num']} (id {data['id']}):\n"
                f"{textwrap.shorten(data.get('description', '-'), 200, placeholder='...')}"
            )
            await _send_to_staff(txt, url=url)

        elif channel == _REQ_UPD_CH:
            new_h = _human_status(data["new_status"], kind="req")
            old_h = _human_status(data["old_status"], kind="req")
            url = f"https://{settings.bot_webhook_host}/chat/{data['user_id']}/{data['id']}"
            txt_staff = (
                f"ℹ️ Статус заявки №{data['num']} изменён: "
                f"*{old_h}* → *{new_h}*"
            )
            await _send_to_staff(txt_staff, url=url)

            txt_user = (
                f"ℹ️ Вашей заявке №{data['num']} присвоен статус:\n"
                f"*{new_h}*"
            )
            await _send_to_user(data["user_id"], txt_user)

        elif channel == _NEW_ORD_CH:
            url = f"https://{settings.bot_webhook_host}/chat/{data['user_id']}/{data.get('request_id') or 0}"
            txt = (
                f"‼️ *Новый заказ* №{data['id']}"
                + (f" (по заявке #{data['request_id']})" if data.get("request_id") else "")
                + f"\nСумма: {data.get('total_price') or 0:,.0f}₽"
            )
            await _send_to_staff(txt, url=url)

        elif channel == _ORD_UPD_CH:
            new_h = _human_status(data["new_status"], kind="ord")
            old_h = _human_status(data["old_status"], kind="ord")

            url = f"https://{settings.bot_webhook_host}/chat/{data['user_id']}/{data.get('request_id') or 0}"
            txt_staff = (
                f"ℹ️ Статус заказа №{data['id']} изменён: "
                f"*{old_h}* → *{new_h}*"
            )
            await _send_to_staff(txt_staff, url=url)

            if new_h == 'доставлен':
                txt_user = (
                    f"ℹ️ Ваш заказ №{data['id']} доставлен по адресу г. Архангельск, ул. Тимме Я 30, первый этаж."
                )
            else:
                txt_user = (
                    f"ℹ️ Статус заказа №{data['id']} изменён:\n"
                    f"*{old_h}* → *{new_h}*"
                )
            await _send_to_user(data["user_id"], txt_user)

        else:
            logger.warning("Unknown channel %s", channel)

    for ch in (_NEW_REQ_CH, _REQ_UPD_CH, _NEW_ORD_CH, _ORD_UPD_CH):
        await pg.add_listener(ch, handler)
    logger.info("PG LISTEN started")

    try:
        await stop.wait()
    finally:
        for ch in (_NEW_REQ_CH, _REQ_UPD_CH, _NEW_ORD_CH, _ORD_UPD_CH):
            await pg.remove_listener(ch, handler)
        await pg.close()
        logger.info("PG LISTEN stopped")
