from __future__ import annotations
from typing import List

from aiogram import types
from aiogram.filters.callback_data import CallbackData
from aiogram.utils.keyboard import InlineKeyboardBuilder

from shared.models import Order

PER_PAGE = 5


class OrdPageCB(CallbackData, prefix="ord_page"):
    page: int


class OrdViewCB(CallbackData, prefix="ord_view"):
    ord_id: int


class OrdSendCB(CallbackData, prefix="ord_send"):
    ord_id: int


class OrdCancelCB(CallbackData, prefix="ord_cancel"):
    ord_id: int


def _order_preview(order: Order) -> str:
    total = sum((it.price or 0) * (it.quantity or 0) for it in order.ordered_items)
    items_cnt = len(order.ordered_items)
    money = f"{total:,.0f} ₽"
    return f"Заказ №{order.id} x{items_cnt} - {money}"


def list_kb(page: int, total: int, orders: List[Order]) -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()

    for o in orders:
        kb.button(
            text=_order_preview(o),
            callback_data=OrdViewCB(ord_id=o.id).pack()
        )

    kb.adjust(1)

    max_page = max(0, (total + PER_PAGE - 1) // PER_PAGE - 1)
    if max_page:
        nav_prev = types.InlineKeyboardButton(
            text="‹",
            callback_data=OrdPageCB(page=page - 1).pack(),
            disabled=(page == 0),
        )
        nav_info = types.InlineKeyboardButton(
            text=f"{page + 1}/{max_page + 1}",
            callback_data="info",
            disabled=True,
        )
        nav_next = types.InlineKeyboardButton(
            text="›",
            callback_data=OrdPageCB(page=page + 1).pack(),
            disabled=(page == max_page),
        )
        kb.row(nav_prev, nav_info, nav_next)

    return kb


def card_kb(ord_id: int, cancellable: bool = False) -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(
        text="✉ Написать менеджеру",
        callback_data=OrdSendCB(ord_id=ord_id).pack()
    )
    if cancellable:
        kb.button(
            text="❌ Отменить заказ",
            callback_data=OrdCancelCB(ord_id=ord_id).pack()
        )
        kb.adjust(1)
    return kb
