from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton
import bot.constants as C
import bot.locale as L
from aiogram.filters.callback_data import CallbackData

from shared.models import Car


class GarageCB(CallbackData, prefix=C.MENU_CARS_PAGE):
    page: int


class CarViewCB(CallbackData, prefix=C.CB_VIEW_CAR):
    car_id: int


class CarEditCB(CallbackData, prefix=C.CB_EDIT_CAR):
    car_id: int


class CarDelCB(CallbackData, prefix=C.CB_DEL_CAR):
    car_id: int


PER_PAGE = 5


def garage_kb(page: int, total: int, cars: list[Car]) -> InlineKeyboardBuilder:
    pages = (total + PER_PAGE - 1) // PER_PAGE
    b = InlineKeyboardBuilder()

    b.button(
        text=L.BTN_ADD_CAR,
        callback_data=C.MENU_ADD_CAR
    )
    b.adjust(1)

    for car in cars:
        title = f"{car.brand or ''} {car.model or ''}".strip() or (f"VIN: {car.vin}" if car.vin else "Без названия")
        plate = f" ({car.plate_number})" if car.plate_number else ""
        b.button(text=title + plate, callback_data=CarViewCB(car_id=car.id).pack())
    b.adjust(1)

    # pagination
    if pages > 1:
        row: list[InlineKeyboardButton] = []

        if page > 0:
            row.append(
                InlineKeyboardButton(text="<", callback_data=GarageCB(page=page - 1).pack())
            )
        else:
            row.append(
                InlineKeyboardButton(text="<", callback_data=C.CB_INFO)
            )

        row.append(InlineKeyboardButton(text=f"{page+1}/{pages}", callback_data=C.CB_INFO))

        if page < pages - 1:
            row.append(
                InlineKeyboardButton(text=">", callback_data=GarageCB(page=page + 1).pack())
            )
        else:
            row.append(
                InlineKeyboardButton(text=">",  callback_data=C.CB_INFO)
            )
        b.row(*row)

    b.row(
        InlineKeyboardButton(text=L.BTN_TO_HOME, callback_data=C.MENU_HOME)
    )

    return b


def after_add_kb() -> InlineKeyboardBuilder:
    b = InlineKeyboardBuilder()

    b.button(
        text=L.BTN_ADD_OTHER_CAR,
        callback_data=C.MENU_ADD_CAR
    )
    b.adjust(1)

    b.row(
        InlineKeyboardButton(text=L.BTN_MY_CARS, callback_data=C.MENU_MY_CARS)
    )

    b.row(
        InlineKeyboardButton(text=L.BTN_TO_HOME, callback_data=C.MENU_HOME)
    )

    return b


def car_card_kb(car_id: int) -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text=L.BTN_EDIT,   callback_data=CarEditCB(car_id=car_id).pack())
    kb.button(text=L.BTN_DELETE, callback_data=CarDelCB(car_id=car_id).pack())
    kb.adjust(1)
    return kb
