from aiogram import types
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton
from shared.models import Car
import bot.constants as C
import bot.locale as L


class ReqStateCB(CallbackData, prefix=C.CB_REQ_STATE):
    is_new: bool


class ReqCarPageCB(CallbackData, prefix=C.CB_REQ_CAR_PAGE):
    page: int


class ReqCarPickCB(CallbackData, prefix=C.CB_REQ_CAR_CHOOSE):
    car_id: int


def kb_skip() -> types.ReplyKeyboardMarkup:
    return types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text=L.BTN_SKIP)]],
        resize_keyboard=True
    )


def kb_next() -> types.ReplyKeyboardMarkup:
    return types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text=L.BTN_CONTINUE)]],
        resize_keyboard=True
    )


def part_state_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text=L.BTN_NEW_PART,  callback_data=ReqStateCB(is_new=True).pack())
    kb.button(text=L.BTN_USED_PART, callback_data=ReqStateCB(is_new=False).pack())
    kb.row(InlineKeyboardButton(text=L.BTN_EXIT, callback_data=C.CB_REQ_CONFIRM_NO))
    return kb


PER_PAGE = 5


def choose_car_kb(page: int, total: int, cars: list[Car]):
    pages = (total + PER_PAGE - 1) // PER_PAGE
    b = InlineKeyboardBuilder()

    b.button(text=L.BTN_NOT_FROM_GARAGE, callback_data=C.CB_REQ_CAR_NONE)
    b.adjust(1)

    for car in cars:
        title = f"{car.brand or ''} {car.model or ''}".strip() or "Без названия"
        plate = f" — {car.plate_number}" if car.plate_number else ""
        b.button(text=title + plate, callback_data=ReqCarPickCB(car_id=car.id).pack())
    b.adjust(1)

    if pages > 1:
        row = [InlineKeyboardButton(
            text="<" if page > 0 else " ",
            callback_data=ReqCarPageCB(page=page - 1).pack() if page > 0 else C.CB_INFO
        ), InlineKeyboardButton(text=f"{page + 1}/{pages}", callback_data=C.CB_INFO), InlineKeyboardButton(
            text=">" if page < pages - 1 else " ",
            callback_data=ReqCarPageCB(page=page + 1).pack() if page < pages - 1 else C.CB_INFO
        )]
        b.row(*row)

    b.row(InlineKeyboardButton(text=L.BTN_EXIT, callback_data=C.CB_REQ_CONFIRM_NO))
    return b

# TODO: check and remove L.BTN_ADD_TO_GARAGE_SWITCH & C.CB_TOGGLE_SAVE_CAR


def confirm_request_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text=L.BTN_CONFIRM_REQUEST, callback_data=C.CB_REQ_CONFIRM_OK)
    kb.button(text=L.BTN_CANCEL_ACTION,   callback_data=C.CB_REQ_CONFIRM_NO)
    kb.adjust(1)
    return kb
