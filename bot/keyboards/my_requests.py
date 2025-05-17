from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton
from shared.models import Request, RequestStatus
import bot.constants as C
import bot.locale as L

PER_PAGE = 5


class ReqPageCB(CallbackData, prefix=C.CB_REQ_PAGE):
    page: int


class ReqViewCB(CallbackData, prefix=C.CB_REQ_VIEW):
    req_id: int


class ReqCancelCB(CallbackData, prefix=C.CB_REQ_CANCEL):
    req_id: int


class ReqContactCB(CallbackData, prefix=C.CB_REQ_SEND):
    req_id: int


def list_kb(page: int, total: int, requests: list[Request]):
    pages = (total + PER_PAGE - 1) // PER_PAGE
    kb = InlineKeyboardBuilder()

    for r in requests:
        title = f"{L.REQ_ITEM_PREFIX}{r.num} - {r.status.value}"
        kb.button(text=title, callback_data=ReqViewCB(req_id=r.id).pack())
    kb.adjust(1)

    if pages > 1:
        row = [
            InlineKeyboardButton(text="<", callback_data=ReqPageCB(page=page-1).pack() if page else C.CB_INFO),
            InlineKeyboardButton(text=f"{page+1}/{pages}", callback_data=C.CB_INFO),
            InlineKeyboardButton(text=">", callback_data=ReqPageCB(page=page+1).pack() if page < pages-1 else C.CB_INFO)
        ]
        kb.row(*row)

    kb.row(InlineKeyboardButton(text=L.BTN_TO_HOME, callback_data=C.MENU_HOME))
    return kb


def card_kb(req_id: int):
    kb = InlineKeyboardBuilder()
    kb.button(text=L.BTN_SEND_MESSAGE,   callback_data=ReqContactCB(req_id=req_id).pack())
    kb.button(text=L.BTN_CANCEL_REQUEST, callback_data=ReqCancelCB(req_id=req_id).pack())
    kb.adjust(1)
    return kb
