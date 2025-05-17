from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton
import bot.locale as L
import bot.constants as C


def main_menu_kb():
    kb = InlineKeyboardBuilder()
    kb.add(InlineKeyboardButton(text=L.BTN_MAKE_REQUEST, callback_data=C.MENU_MAKE_REQUEST))
    kb.add(InlineKeyboardButton(text=L.BTN_AI_CHAT, callback_data=C.MENU_AI_CHAT))
    kb.add(InlineKeyboardButton(text=L.BTN_CHECK_STOCK, callback_data=C.MENU_CHECK_STOCK))
    kb.add(InlineKeyboardButton(text=L.BTN_MY_REQUESTS, callback_data=C.MENU_MY_REQUESTS))
    kb.add(InlineKeyboardButton(text=L.BTN_MY_ORDERS, callback_data=C.MENU_MY_ORDERS))
    kb.add(InlineKeyboardButton(text=L.BTN_MY_CARS, callback_data=C.MENU_MY_CARS))
    kb.add(InlineKeyboardButton(text=L.BTN_HELP, callback_data=C.MENU_HELP))
    kb.adjust(1)
    return kb.as_markup()
