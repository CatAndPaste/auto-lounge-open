from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

import bot.constants as C
import bot.locale as L
from bot.handlers.add_car.form import start_car_form
from bot.handlers.requests.form import start_from_cmd
from bot.handlers.requests.message_fsm import start_msg_fsm

from bot.keyboards.main_menu import main_menu_kb
from bot.handlers.requests.list import _send_page as send_req_page
from bot.handlers.cars import _show_page as send_cars_page
from bot.handlers.orders import _send_page as send_orders_page
from shared.models import User

router = Router()

HELP_KB = types.InlineKeyboardMarkup(
    inline_keyboard=[
        [types.InlineKeyboardButton(text=L.BTN_WRITE_US,
                                    callback_data="help_write_us")],
        [types.InlineKeyboardButton(text=L.BTN_TO_HOME,
                                    callback_data=C.MENU_HOME)],
    ]
)


@router.callback_query(F.data == "info")
async def menu_add_car(cb: types.CallbackQuery):
    await cb.answer()


@router.message(Command("start"))
async def cmd_start(msg: types.Message):
    await msg.answer(L.START_TEXT, reply_markup=main_menu_kb())


@router.message(Command("new_request"))
async def cmd_new_req(msg: types.Message, state: FSMContext):
    await start_from_cmd(msg, state)


@router.message(Command("requests"))
async def cmd_requests(msg: types.Message, session: AsyncSession, user: User):
    await send_req_page(msg, session, user.id, 0)


@router.message(Command("cars"))
async def cmd_cars(msg: types.Message, session: AsyncSession, user: User):
    await send_cars_page(msg, session, user.id, page=0)


@router.message(Command("about", "help"))
async def cmd_help(msg: types.Message, state: FSMContext):
    await state.clear()
    await msg.answer(L.HELP_TEXT, reply_markup=HELP_KB)


@router.message(Command("orders"))
async def cmd_orders(msg: types.Message,
                     session: AsyncSession,
                     user: User):
    await send_orders_page(msg, session, user.id, 0)


@router.callback_query(F.data == "help_write_us")
async def cb_help_write(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    await start_msg_fsm(cb.message, state, req_id=None, order_id=None)


@router.callback_query(F.data == C.MENU_ADD_CAR)
async def menu_add_car(cb: types.CallbackQuery, session: AsyncSession, user: User, state: FSMContext):
    await cb.answer()
    await start_car_form(cb.message, state, session, user)


@router.callback_query(F.data == C.MENU_HOME)
async def back_home(cb: types.CallbackQuery):
    await cb.answer()
    await cb.message.edit_text(
        L.START_TEXT,
        reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == C.MENU_HELP)
async def cb_help(cb: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.answer()
    await cb.message.edit_text(L.HELP_TEXT, reply_markup=HELP_KB)
    await state.clear()


@router.callback_query(F.data.startswith("m_"))
async def soon(cb: types.CallbackQuery):
    await cb.answer(L.WIP, show_alert=True)
