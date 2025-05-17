from __future__ import annotations

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

import bot.constants as C
from bot.keyboards.my_requests import (
    PER_PAGE,
    ReqPageCB,
    ReqViewCB,
    list_kb,
)
from bot.utils.messages import safe_edit
from shared.models import Request, RequestStatus, User

router = Router(name="my_requests")


def _car_title(req: Request) -> str:
    if req.car is None:
        return "Не в гараже"
    if any((req.car.brand, req.car.model)):
        return f"{(req.car.brand or '').strip()} {(req.car.model or '').strip()}".strip()
    return f"VIN: {req.car.vin}" if req.car.vin else "Не в гараже"


def card_kb_for_req(req: Request) -> types.InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="💬 Написать",
        callback_data=f"{C.CB_REQ_SEND}:{req.id}",
    )
    if req.status not in {RequestStatus.cancelled, RequestStatus.cancelled_by_client, RequestStatus.completed}:
        builder.button(
            text="❌ Отменить",
            callback_data=f"{C.CB_REQ_CANCEL}:{req.id}",
        )
    builder.adjust(2)
    return builder.as_markup()


@router.callback_query(F.data == C.MENU_MY_REQUESTS)
async def show_first(cb: types.CallbackQuery, session: AsyncSession, user: User):
    await cb.answer()
    await _send_page(cb.message, session, user.id, 0)


@router.callback_query(ReqPageCB.filter())
async def page(
    cb: types.CallbackQuery,
    callback_data: ReqPageCB,
    session: AsyncSession,
    user: User,
):
    await cb.answer()
    await _send_page(cb.message, session, user.id, callback_data.page)


async def _send_page(msg: types.Message, session: AsyncSession, uid: int, page: int):
    total = await session.scalar(
        select(func.count()).select_from(
            select(Request.id).where(Request.user_id == uid).subquery()
        )
    )
    pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, pages - 1))

    reqs = (
        (
            await session.execute(
                select(Request)
                .where(Request.user_id == uid)
                .order_by(Request.created_at.desc())
                .offset(page * PER_PAGE)
                .limit(PER_PAGE)
                .options(selectinload(Request.car))
            )
        )
        .scalars()
        .all()
    )
    text = "Заявок пока нет." if total == 0 else "Ваши заявки:"
    await safe_edit(
        msg,
        text,
        reply_markup=list_kb(page, total, list(reqs)).as_markup(),
    )


@router.callback_query(ReqViewCB.filter())
async def view(
    cb: types.CallbackQuery,
    callback_data: ReqViewCB,
    session: AsyncSession,
    user: User,
):
    await cb.answer()
    req = await session.get(Request, callback_data.req_id, options=[selectinload(Request.car)])
    if not req or req.user_id != user.id:
        return await cb.message.answer("🚫 Заявка не найдена.")

    text_parts = [
        f"*Заявка №{req.num}*",
        f"*Статус:* {req.status.value}",
        f"*Авто:* {_car_title(req)}",
    ]
    if req.description:
        text_parts.append(f"*Описание:*\n{req.description}")
    card_text = "\n".join(text_parts)

    await cb.message.answer(
        card_text,
        parse_mode="Markdown",
        reply_markup=card_kb_for_req(req),
    )


@router.callback_query(F.data.startswith(C.CB_REQ_CANCEL))
async def cancel_req(cb: types.CallbackQuery, session: AsyncSession, user: User):
    _, _, sid = cb.data.partition(":")
    req_id = int(sid)
    await cb.answer()

    q = (
        update(Request)
        .where(Request.id == req_id, Request.user_id == user.id)
        .values(status=RequestStatus.cancelled_by_client)
        .execution_options(synchronize_session="fetch")
    )
    await session.execute(q)
    await session.commit()

    await safe_edit(cb.message, "❌ Заявка отменена.", reply_markup=None)


@router.callback_query(F.data.startswith(C.CB_REQ_SEND))
async def send_msg(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    req_id = int(cb.data.split(":")[1])

    from .message_fsm import start_msg_fsm
    await start_msg_fsm(cb.message, state, req_id=req_id)