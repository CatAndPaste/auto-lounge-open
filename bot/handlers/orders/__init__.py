from __future__ import annotations

from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

import bot.constants as C
from bot.handlers.requests.message_fsm import start_msg_fsm
from bot.keyboards.my_orders import (
    PER_PAGE, OrdPageCB, OrdViewCB, OrdSendCB,
    list_kb, card_kb, OrdCancelCB
)
from bot.loader import logger
from bot.utils.messages import safe_edit
from shared.models import Order, Request, User, OrderStatus

router = Router(name="my_orders")


@router.callback_query(F.data == C.MENU_MY_ORDERS)
async def first_page(cb: types.CallbackQuery,
                     session: AsyncSession,
                     user: User):
    await cb.answer()
    await _send_page(cb.message, session, user.id, 0)


@router.callback_query(OrdPageCB.filter())
async def paginate(cb: types.CallbackQuery,
                   callback_data: OrdPageCB,
                   session: AsyncSession,
                   user: User):
    await cb.answer()
    await _send_page(cb.message, session, user.id, callback_data.page)


async def _send_page(msg: types.Message,
                     session: AsyncSession,
                     uid: int,
                     page: int) -> None:
    orders_subq = (
        select(Order.id)
        .join(Request)
        .where(Request.user_id == uid)
        .subquery()
    )

    total: int = await session.scalar(select(func.count()).select_from(orders_subq))
    pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, pages - 1))

    orders = (
        await session.scalars(
            select(Order)
            .join(Request)
            .where(Request.user_id == uid)
            .order_by(Order.created_at.desc())
            .offset(page * PER_PAGE)
            .limit(PER_PAGE)
            .options(selectinload(Order.ordered_items))
        )
    ).all()
    logger.info(f"orders: {list(orders)}")

    caption = "История заказов пуста." if total == 0 else "Ваши заказы:"
    await safe_edit(
        msg,
        caption,
        reply_markup=list_kb(page, total, list(orders)).as_markup()
    )


@router.callback_query(OrdViewCB.filter())
async def view_card(cb: types.CallbackQuery,
                    callback_data: OrdViewCB,
                    session: AsyncSession,
                    user: User):
    await cb.answer()

    order: Order | None = await session.get(
        Order,
        callback_data.ord_id,
        options=(
            selectinload(Order.ordered_items),
            selectinload(Order.request).selectinload(Request.user),
        )
    )
    if not order or order.request.user_id != user.id:
        return await cb.message.answer("🚫 Заказ не найден.")

    money = lambda x: f"{x:,.0f} ₽".replace(",", " ")
    parts = [
        f"*Заказ №{order.id}* — {order.status.value}",
        "",
        "*Состав:*",
    ]
    total = 0
    for item in order.ordered_items:
        subtotal = (item.price or 0) * (item.quantity or 0)
        total += subtotal
        parts.append(
            f"• {item.name} ×{item.quantity} — {money(subtotal)}"
        )

    parts.insert(2, f"*Сумма:* {money(total)}\n")
    text = "\n".join(parts)

    await cb.message.answer(
        text,
        parse_mode="Markdown",
        reply_markup=card_kb(order.id, bool(order.status != OrderStatus.cancelled_by_client
                                            and order.status != OrderStatus.cancelled
                                            and order.status != OrderStatus.delivered)
                             ).as_markup()
    )


@router.callback_query(F.data == "ord_back")
async def back_to_list(cb: types.CallbackQuery,
                       session: AsyncSession,
                       user: User):
    await cb.answer()
    await _send_page(cb.message, session, user.id, 0)


@router.callback_query(OrdSendCB.filter())
async def send_message(cb: types.CallbackQuery,
                       callback_data: OrdSendCB,
                       state: FSMContext):
    await cb.answer()
    await start_msg_fsm(cb.message, state,
                        request_id=None,
                        order_id=callback_data.ord_id)


@router.callback_query(OrdCancelCB.filter())
async def cancel_order(cb: types.CallbackQuery,
                       callback_data: OrdSendCB,
                       state: FSMContext,
                       session: AsyncSession,
                       user: User):
    await cb.answer()

    q = (
        update(Order)
        .where(Order.id == int(callback_data.ord_id),
               Order.request_id == Request.id,
               Request.user_id == user.id)
        .values(status=OrderStatus.cancelled_by_client)
        .execution_options(synchronize_session="fetch")
    )
    await session.execute(q)
    await session.commit()

    await safe_edit(cb.message, "❌ Заказ отменён", reply_markup=None)
