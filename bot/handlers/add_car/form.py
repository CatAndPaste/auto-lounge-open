import asyncio
import json
from dataclasses import dataclass
from typing import Callable, Awaitable, Optional, Literal, Any

from aiogram import Router, F, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from sqlalchemy.ext.asyncio import AsyncSession

import bot.constants as C
import bot.locale as L
from bot.loader import vin_service
from bot.keyboards.add_car import reply_step_kb, kb_auto_confirm, kb_final_confirm
from bot.loader import logger
from bot.utils.validators import is_valid_vin, is_valid_year
from shared.crud.car import create_car
from shared.crud.user import update_user
from shared.models import User
from shared.utils import stringify
from ...keyboards.cars import after_add_kb
from . import AddCarFSM

router = Router(name="add_car_form")

FETCH_TIMEOUT = 30                  # vinformer timeour, seconds
KB_STATE_KEY = "kb_msg_id"          # inline msg ID


# step logic
@dataclass(frozen=True, slots=True)
class Step:
    state: State
    name: str
    field: str
    validator: Callable[[str], bool]


STEPS: list[Step] = [
    Step(AddCarFSM.brand, L.STEP_BRAND, "brand", lambda t: bool(t.strip())),
    Step(AddCarFSM.model, L.STEP_MODEL, "model", lambda t: bool(t.strip())),
    Step(AddCarFSM.year, L.STEP_YEAR, "year", is_valid_year),
    Step(AddCarFSM.plate, L.STEP_PLATE, "plate", lambda t: bool(t.strip())),
]


def _step_index(state_name: str) -> int:
    return next(i for i, s in enumerate(STEPS) if s.state.state == state_name)


def get_step(state_name: str) -> Step:
    return STEPS[_step_index(state_name)]


def prev_step(state_name: str) -> Step | None:
    idx = _step_index(state_name)
    return STEPS[idx - 1] if idx > 0 else None


def next_step_name(state_name: str) -> str | Literal["process_input"]:
    idx = _step_index(state_name)
    return STEPS[idx + 1].state.state if idx < len(STEPS) - 1 else "process_input"


# helpers

async def cancel_form(
    upd: types.Message | types.CallbackQuery,
    state: FSMContext,
    text: Optional[str] = None,
):
    if text is None:
        data = await state.get_data()
        text = data.get("cancel_msg", L.MSG_CAR_ADD_CANCELLED)

    await state.clear()
    if isinstance(upd, types.CallbackQuery):
        await upd.answer()
        await upd.message.answer(text, reply_markup=types.ReplyKeyboardRemove())
    else:
        await upd.answer(text, reply_markup=types.ReplyKeyboardRemove())


async def reply_or_new(
    upd: types.Message | types.CallbackQuery,
    state: FSMContext,
    *,
    text: str,
    reply_markup: types.InlineKeyboardMarkup,
) -> None:
    bot = upd.bot
    chat_id: int = (upd.message.chat.id if isinstance(upd, types.CallbackQuery) else upd.chat.id)
    data = await state.get_data()
    old_id: int | None = data.get(KB_STATE_KEY)

    if old_id:
        try:
            await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup,
                                   parse_mode="Markdown", reply_to_message_id=old_id)
            return
        except TelegramBadRequest:
            pass

        await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup,
                               parse_mode="Markdown")
        return

    await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup,
                           parse_mode="Markdown")


MANUAL_STATE_NAMES = tuple(s.state.state for s in STEPS)
ALL_STATES = MANUAL_STATE_NAMES + (
    AddCarFSM.vin.state,
    AddCarFSM.confirm_auto.state,
    AddCarFSM.confirm_manual.state,
)


@router.message(
    StateFilter(*ALL_STATES),
    lambda m: m.text and (m.text.casefold() == L.BTN_CANCEL.casefold() or m.text.startswith("/")),
)
async def _global_cancel(msg: types.Message, state: FSMContext):
    await cancel_form(msg, state)


@router.message(
    StateFilter(*MANUAL_STATE_NAMES),
    lambda m: m.text and m.text.casefold() == L.BTN_BACK.casefold(),
)
async def _global_back(msg: types.Message, state: FSMContext):
    if prev := prev_step(await state.get_state()):
        await ask_manual_step(msg, state, prev.state.state, back=True)


# entry points

async def start_car_form(
    message: types.Message,
    state: FSMContext,
    session: AsyncSession,
    user: User,
    *,
    prev_data: Optional[dict] = None,
    vin_required: bool = True,
    on_finish: Optional[
        Callable[[types.Message | types.CallbackQuery, FSMContext, AsyncSession | None], Awaitable[None]]
    ] = None,
):
    await state.clear()

    if prev_data:
        await state.update_data(**prev_data)
    if on_finish:
        await state.update_data(_on_finish=on_finish)

    await state.update_data(
        cancel_msg=L.MSG_CAR_EDIT_CANCELLED if not vin_required else L.MSG_CAR_ADD_CANCELLED
    )

    if vin_required:
        text = L.MSG_VIN_PROMPT
        if not user.agreed_to_eula:
            text += "\n\n" + L.POSTFIX_EULA
        await message.answer(text, reply_markup=reply_step_kb())
        await state.set_state(AddCarFSM.vin)
    else:
        await ask_manual_step(message, state, AddCarFSM.brand.state)


# VIN

@router.message(AddCarFSM.vin)
async def vin_entered(msg: types.Message, session: AsyncSession, user: User, state: FSMContext):
    if not msg.text:
        return await msg.answer(L.MSG_VIN_TEXT_ONLY, reply_markup=reply_step_kb())

    if not user.agreed_to_eula:
        try:
            await update_user(session, user, agreed_to_eula=True)
        except Exception as e:
            logger.error(f"Something went wrong while updating user: {e}")

    vin = msg.text.strip().upper()

    if not is_valid_vin(vin):
        return await msg.answer(L.MSG_VIN_INVALID)

    from shared.crud.car import car_exists
    if await car_exists(session, user_id=user.id, vin=vin):
        await msg.answer(L.MSG_VIN_DUPLICATE, reply_markup=after_add_kb().as_markup())
        return await state.clear()

    await state.update_data(vin=vin)
    wait = await msg.answer(L.MSG_FETCHING_CAR)

    try:
        raw, _human = await asyncio.wait_for(vin_service.decode(vin), timeout=FETCH_TIMEOUT)
    except Exception as e:
        logger.error(f"vinformer error: {e}")
        return await ask_manual_step(msg, state, AddCarFSM.brand.state)
    finally:
        try:
            await wait.delete()
        except TelegramBadRequest:
            pass

    brand, model, year = vin_service.extract_brand_model_year(raw)

    await state.update_data(
        brand=brand,
        model=model,
        year=year,
        info=json.dumps(_human, ensure_ascii=False),
    )

    txt = stringify(
        L.TEMPLATE_CAR_FOUND,
        brand=brand or "-",
        model=model or "-",
        year=year or "-",
        plate="-",
    )
    await reply_or_new(msg, state, text=txt, reply_markup=kb_auto_confirm())
    await state.set_state(AddCarFSM.confirm_auto)


@router.callback_query(AddCarFSM.confirm_auto, F.data == C.CB_ADD_CAR_OK)
async def auto_ok(cb: types.CallbackQuery, state: FSMContext, session: AsyncSession, user: User):
    await cb.answer()
    await _final_save(state, session, user, cb.message)


@router.callback_query(AddCarFSM.confirm_auto, F.data == C.CB_ADD_CAR_EDIT)
async def auto_edit(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    await ask_manual_step(cb.message, state, AddCarFSM.brand.state)


@router.callback_query(AddCarFSM.confirm_auto, F.data == C.CB_ADD_CAR_CANCEL)
async def auto_cancel(cb: types.CallbackQuery, state: FSMContext):
    await cancel_form(cb, state)


# manual steps

@router.message(StateFilter(*MANUAL_STATE_NAMES))
async def manual_step(msg: types.Message, state: FSMContext, session: AsyncSession):
    if not msg.text:
        return await msg.answer(L.MSG_TEXT_ONLY, reply_markup=reply_step_kb(back=True))

    text = msg.text.strip()
    cur_state = await state.get_state()
    step = get_step(cur_state)

    if not step.validator(text):
        return await msg.answer(L.MSG_INPUT_INVALID)

    await state.update_data(**{step.field: text})
    nxt = next_step_name(cur_state)

    if nxt == "process_input":
        data = await state.get_data()
        if (fn := data.get("_on_finish")):
            return await fn(msg, state, session)
        return await final_check(msg, state)

    await ask_manual_step(msg, state, nxt)


# step prompt

async def ask_manual_step(
    upd: types.Message | types.CallbackQuery,
    state: FSMContext,
    target_state: str,
    *,
    back: bool = False,
):
    data = await state.get_data()
    st = get_step(target_state)
    cur_val = data.get(st.field, None)

    if cur_val:
        txt = stringify(
            L.TEMPLATE_STEP_PROMPT,
            step=_step_index(target_state) + 1,
            name=st.name,
            current=cur_val or "-",
        )
    else:
        txt = stringify(
            L.TEMPLATE_STEP_PROMPT_EMPTY,
            step=_step_index(target_state) + 1,
            name=st.name
        )
    kb_reply = reply_step_kb(back=(st.state != AddCarFSM.brand))

    if isinstance(upd, types.CallbackQuery):
        await upd.answer()
        await upd.message.answer(txt, reply_markup=kb_reply)
    else:
        await upd.answer(txt, reply_markup=kb_reply)

    await state.set_state(target_state)


# edit?

@router.callback_query(AddCarFSM.confirm_manual, F.data == C.CB_ADD_CAR_EDIT)
async def manual_edit_again(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    await ask_manual_step(cb.message, state, AddCarFSM.brand.state)


# final checks

async def final_check(upd: types.Message | types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    txt = stringify(
        L.TEMPLATE_FINAL_CHECK,
        vin=data.get("vin"),
        brand=data.get("brand", "-"),
        model=data.get("model", "-"),
        year=data.get("year", "-"),
        plate=data.get("plate", "-"),
    )
    await reply_or_new(upd, state, text=txt, reply_markup=kb_final_confirm())
    await state.set_state(AddCarFSM.confirm_manual)


# save

@router.callback_query(AddCarFSM.confirm_manual, F.data == C.CB_ADD_CAR_SAVE)
async def manual_save(cb: types.CallbackQuery, state: FSMContext, session: AsyncSession, user: User):
    await cb.answer()
    await _final_save(state, session, user, cb.message)


async def _final_save(state: FSMContext, session: AsyncSession, user: User, message: types.Message):
    d = await state.get_data()
    await create_car(
        session,
        user_id=user.id,
        vin=d["vin"],
        brand=d.get("brand"),
        model=d.get("model"),
        year=int(d["year"]) if d.get("year") else None,
        plate_number=d.get("plate"),
        info=d.get("info"),
    )
    await message.answer(L.MSG_CAR_SAVED, reply_markup=after_add_kb().as_markup())
    await state.clear()


# inline expected, but got text
@router.message(StateFilter(AddCarFSM.confirm_auto, AddCarFSM.confirm_manual))
async def need_inline(msg: types.Message, state: FSMContext):
    try:
        await msg.delete()
    except TelegramBadRequest:
        pass

    cur_state = await state.get_state()
    kb = kb_auto_confirm() if cur_state == AddCarFSM.confirm_auto.state else kb_final_confirm()
    await reply_or_new(msg, state, text=L.MSG_USE_INLINE, reply_markup=kb)
