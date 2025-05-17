from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
import bot.locale as L
import bot.constants as C


def reply_step_kb(back: bool = False) -> ReplyKeyboardMarkup:
    row = [KeyboardButton(text=L.BTN_CANCEL)]
    if back:
        row.insert(0, KeyboardButton(text=L.BTN_BACK))
    return ReplyKeyboardMarkup(keyboard=[row], resize_keyboard=True)


def kb_auto_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=L.BTN_CONFIRM, callback_data=C.CB_ADD_CAR_OK),
            InlineKeyboardButton(text=L.BTN_EDIT, callback_data=C.CB_ADD_CAR_EDIT),
        ],
        [InlineKeyboardButton(text=L.BTN_EXIT, callback_data=C.CB_ADD_CAR_CANCEL)],
    ])


def kb_final_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=L.BTN_SAVE_CAR, callback_data=C.CB_ADD_CAR_SAVE)],
        [InlineKeyboardButton(text=L.BTN_EDIT, callback_data=C.CB_ADD_CAR_EDIT)],
    ])
