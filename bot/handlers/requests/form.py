# bot/handlers/requests/form.py
from __future__ import annotations

import json
import mimetypes
from pathlib import Path
from typing import Any, List

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

import bot.constants as C
import bot.locale as L
from bot.config import settings
from bot.keyboards.add_car import reply_step_kb
from bot.keyboards.requests import (
    PER_PAGE,
    ReqCarPageCB,
    ReqCarPickCB,
    ReqStateCB,
    choose_car_kb,
    confirm_request_kb,
    kb_next,
    kb_skip,
    part_state_kb,
)
from bot.loader import logger, vin_service
from bot.utils.validators import is_valid_phone, is_valid_vin
from shared.crud.car import car_exists
from shared.crud.message import create_media_message, create_text_message
from shared.crud.request import create_request
from shared.crud.user import update_user
from shared.models import Car, FileType, MessageDirection, User, Staff, StaffRole, Request

router = Router(name="request")

MEDIA_ROOT = Path("/app/media")
MEDIA_URL = f"https://{settings.bot_webhook_host}/media"

KB_STATE_KEY = "kb_msg_id"


class AddRequestFSM(StatesGroup):
    state = State()
    phone = State()
    car_select = State()
    car_new = State()
    vin_confirm = State()
    text = State()
    photos = State()
    confirm = State()


def _to_markup(
        kb: types.InlineKeyboardMarkup | InlineKeyboardBuilder,
) -> types.InlineKeyboardMarkup:
    return kb.as_markup() if isinstance(kb, InlineKeyboardBuilder) else kb


async def send_or_edit_kb(
        upd: types.Message | types.CallbackQuery,
        state: FSMContext,
        *,
        text: str,
        kb: types.InlineKeyboardMarkup | InlineKeyboardBuilder,
        force_new: bool = False,
) -> None:
    markup = _to_markup(kb)
    bot = upd.bot
    chat = upd.message.chat if isinstance(upd, types.CallbackQuery) else upd.chat
    data = await state.get_data()
    old_id = data.get(KB_STATE_KEY)

    if old_id and not force_new:
        try:
            await bot.edit_message_text(
                chat_id=chat.id,
                message_id=old_id,
                text=text,
                reply_markup=markup,
                parse_mode="Markdown",
            )
            return
        except TelegramBadRequest:
            pass

    sent = await bot.send_message(
        chat.id,
        text,
        reply_markup=markup,
        parse_mode="Markdown",
    )
    await state.update_data(**{KB_STATE_KEY: sent.message_id})


def vin_confirm_kb() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text=L.BTN_CONTINUE_AND_ADD,
              callback_data=C.CB_REQ_CONT_ADD)
    kb.button(text=L.BTN_CONTINUE_WITHOUT_ADD,
              callback_data=C.CB_REQ_CONT_SKIP)
    kb.adjust(1)
    return kb


async def _store_photos(bot, ids: List[str]) -> List[dict]:
    files_meta: list[dict] = []
    for fid in ids:
        try:
            file = await bot.get_file(fid)
        except Exception:
            continue

        suffix = Path(file.file_path).suffix or ".jpg"
        local = MEDIA_ROOT / "req_photos" / f"{fid}{suffix}"
        local.parent.mkdir(parents=True, exist_ok=True)
        await bot.download_file(file.file_path, destination=local)

        mime, _ = mimetypes.guess_type(local.name)
        files_meta.append(
            {
                "file_path": str(local.relative_to(MEDIA_ROOT)),
                "file_url": f"{MEDIA_URL}/req_photos/{local.name}",
                "name": local.name,
                "mime": mime or "application/octet-stream",
                "file_type": FileType.image,
                "size": local.stat().st_size if local.exists() else None,
            }
        )
    return files_meta


@router.message(StateFilter(*AddRequestFSM.__all_states__), F.text.startswith("/"))
async def slash_break(msg: types.Message, state: FSMContext):
    await state.clear()
    await msg.answer("Диалог прерван.", reply_markup=types.ReplyKeyboardRemove())


@router.callback_query(F.data == C.MENU_MAKE_REQUEST)
async def start(cb: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.answer()
    await cb.message.answer(
        "Пожалуйста, выберите состояние детали:",
        reply_markup=part_state_kb().as_markup(),
    )
    await state.set_state(AddRequestFSM.state)


async def start_from_cmd(msg: types.Message, state: FSMContext):
    await state.clear()
    await msg.answer(
        "Пожалуйста, выберите состояние детали:",
        reply_markup=part_state_kb().as_markup(),
    )
    await state.set_state(AddRequestFSM.state)


@router.callback_query(AddRequestFSM.state, ReqStateCB.filter())
async def choose_state(
        cb: types.CallbackQuery,
        callback_data: ReqStateCB,
        state: FSMContext,
        user: User,
):
    await cb.answer()
    await state.update_data(is_new=callback_data.is_new)
    await _ask_phone(cb.message, state, user)


async def _ask_phone(msg: types.Message, state: FSMContext, user: User):
    if user.phone_number:
        kb = types.ReplyKeyboardMarkup(
            keyboard=[[types.KeyboardButton(text=user.phone_number),
                       types.KeyboardButton(text="Отмена")]],
            resize_keyboard=True,
        )
    else:
        kb = reply_step_kb()

    text = "Введите номер телефона для связи:"
    if not user.agreed_to_eula:
        text += "\n\n" + L.POSTFIX_EULA
    await msg.answer(text, reply_markup=kb)
    await state.set_state(AddRequestFSM.phone)


@router.message(AddRequestFSM.phone, F.text)
async def phone_entered(
        msg: types.Message,
        state: FSMContext,
        session: AsyncSession,
        user: User,
):
    text = msg.text.strip()

    if text.casefold() == "отмена":
        return await _cancel(msg, state)

    if not user.agreed_to_eula:
        try:
            await update_user(session, user, agreed_to_eula=True)
        except Exception as e:
            logger.error(f"Something went wrong while updating user: {e}")

    if not is_valid_phone(text):
        return await msg.answer("❗️ Неправильный номер, попробуйте ещё раз.")

    await state.update_data(phone=text)
    if user.phone_number != text:
        user.phone_number = text
        await session.commit()

    await _ask_car(msg, state, session, user)


async def _ask_car(
        upd: types.Message | types.CallbackQuery,
        state: FSMContext,
        session: AsyncSession,
        user: User,
        page: int = 0,
):
    total = await session.scalar(
        select(func.count()).select_from(
            select(Car.id).where(Car.user_id == user.id).subquery()
        )
    )
    cars = (
        (
            await session.execute(
                select(Car)
                .where(Car.user_id == user.id)
                .order_by(Car.created_at.desc())
                .offset(page * PER_PAGE)
                .limit(PER_PAGE)
            )
        )
        .scalars()
        .all()
    )

    text = "Пожалуйста, выберите автомобиль:"
    kb = choose_car_kb(page, total, list(cars))

    if isinstance(upd, types.Message):
        remover = await upd.answer("\u2063", reply_markup=types.ReplyKeyboardRemove())
        await remover.delete()

    await send_or_edit_kb(
        upd,
        state,
        text=text,
        kb=kb,
        force_new=isinstance(upd, types.Message),
    )
    await state.set_state(AddRequestFSM.car_select)


@router.callback_query(AddRequestFSM.car_select, ReqCarPageCB.filter())
async def car_page(
        cb: types.CallbackQuery,
        callback_data: ReqCarPageCB,
        state: FSMContext,
        session: AsyncSession,
        user: User,
):
    await cb.answer()
    await _ask_car(cb, state, session, user, callback_data.page)


@router.callback_query(AddRequestFSM.car_select, F.data == C.CB_REQ_CAR_NONE)
async def car_none(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    kb = types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text="Отмена")]],
        resize_keyboard=True,
    )
    await cb.message.answer("Введите VIN автомобиля:", reply_markup=kb)
    await state.update_data(car_id=None)
    await state.set_state(AddRequestFSM.car_new)


@router.message(AddRequestFSM.car_new, F.text)
async def vin_entered(msg: types.Message, state: FSMContext, **_):
    if msg.text.casefold() == "отмена":
        return await _cancel(msg, state)

    vin = msg.text.strip().upper()
    if not is_valid_vin(vin):
        return await msg.answer(
            "❗️ VIN должен содержать *ровно* 17 символов: цифры + лат. буквы (без I/O/Q)."
        )

    await state.update_data(vin=vin)

    await send_or_edit_kb(
        msg, state,
        text=f"*VIN:* `{vin}`\n\nВы можете сохранить машину в гараж, чтобы было проще создавать заявки!",
        kb=vin_confirm_kb(),
        force_new=True,
    )
    await state.set_state(AddRequestFSM.vin_confirm)


@router.callback_query(AddRequestFSM.vin_confirm, F.data == C.CB_REQ_CONT_ADD)
async def vin_add_and_next(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.update_data(save_to_garage=True)
    await _ask_text(cb.message, state)


@router.callback_query(AddRequestFSM.vin_confirm, F.data == C.CB_REQ_CONT_SKIP)
async def vin_next(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.update_data(save_to_garage=False)
    await _ask_text(cb.message, state)


@router.callback_query(AddRequestFSM.vin_confirm, F.data == C.CB_VIN_NEXT)
async def vin_next(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    await _ask_text(cb.message, state)


@router.callback_query(AddRequestFSM.car_select, ReqCarPickCB.filter())
async def car_pick(
        cb: types.CallbackQuery,
        callback_data: ReqCarPickCB,
        state: FSMContext,
):
    await cb.answer()
    await state.update_data(car_id=callback_data.car_id)
    await _ask_text(cb.message, state)


async def _ask_text(msg: types.Message, state: FSMContext):
    rm = await msg.answer("\u2063", reply_markup=types.ReplyKeyboardRemove())
    await rm.delete()

    kb = types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text="Отмена")]],
        resize_keyboard=True,
    )
    await msg.answer("Опишите, что вас интересует:", reply_markup=kb)
    await state.set_state(AddRequestFSM.text)


@router.message(AddRequestFSM.text, F.text)
async def text_entered(msg: types.Message, state: FSMContext):
    if msg.text.casefold() == "отмена":
        return await _cancel(msg, state)

    await state.update_data(description=msg.text.strip())
    await _ask_photos(msg, state)


async def _ask_photos(msg: types.Message, state: FSMContext):
    await msg.answer(
        "Если хотите, прикрепите до 10 фото или нажмите «Пропустить».",
        reply_markup=kb_skip(),
    )
    await state.update_data(photo_ids=[])
    await state.set_state(AddRequestFSM.photos)


@router.message(AddRequestFSM.photos, F.photo)
async def photo_got(msg: types.Message, state: FSMContext):
    d = await state.get_data()
    photos: list[str] = d["photo_ids"]

    if len(photos) >= 10:
        return await msg.answer("✅ Уже 10 фото! Нажмите «Продолжить».")

    photos.append(msg.photo[-1].file_id)
    await state.update_data(photo_ids=photos)

    if len(photos) == 1:
        await msg.answer(
            "Фото добавлено. Можете добавить ещё или нажмите «Продолжить».",
            reply_markup=kb_next(),
        )


@router.message(AddRequestFSM.photos, F.text.casefold().in_(("пропустить", "продолжить")))
async def photos_done(msg: types.Message, state: FSMContext):
    await _confirm(msg, state)


async def _confirm(msg: types.Message, state: FSMContext):
    rm = await msg.answer("\u2063", reply_markup=types.ReplyKeyboardRemove())
    await rm.delete()

    d = await state.get_data()
    has_ph = "Да" if d.get("photo_ids") else "Нет"

    txt = (
        "Проверьте вашу заявку:\n\n"
        f"Состояние: {'Новое' if d['is_new'] else 'Б/У'}\n"
        f"Телефон: {d['phone']}\n"
        f"VIN: `{d.get('vin', '-')}`\n"
        f"Описание: {d['description']}\n"
        f"Фото: {has_ph}\n\n"
        "Всё верно?"
    )
    await send_or_edit_kb(
        msg,
        state,
        text=txt,
        kb=confirm_request_kb(),
        force_new=True,
    )
    await state.set_state(AddRequestFSM.confirm)


@router.callback_query(AddRequestFSM.confirm, F.data == C.CB_REQ_CONFIRM_OK)
async def req_save(
        cb: types.CallbackQuery,
        state: FSMContext,
        session: AsyncSession,
        user: User,
):
    await cb.answer()
    d = await state.get_data()

    # info (humanized)
    info: dict[str, Any] | None = None
    if d.get("car_id"):
        car: Car | None = await session.get(Car, d["car_id"])
        if car and car.info:
            info = json.loads(car.info)
    elif d.get("vin"):
        try:
            raw, _hum = await vin_service.decode(d["vin"])
            info = _hum

            if d.get("save_to_garage") and not await car_exists(session, user_id=user.id, vin=d["vin"]):
                from shared.crud.car import create_car

                br, mo, yr = vin_service.extract_brand_model_year(raw)
                await create_car(
                    session,
                    user_id=user.id,
                    vin=d["vin"],
                    brand=br, model=mo, year=yr,
                    info=json.dumps(_hum, ensure_ascii=False),
                )
        except Exception as e:
            logger.warning("VIN decode failed: %s", e)

    desc = (d["description"][:797] + "...") if len(d["description"]) > 800 else d["description"]
    if d.get("photo_ids"):
        desc += "\n\n(+ фото)"

    req = await create_request(
        session,
        user_id=user.id,
        description=desc,
        car_id=d.get("car_id"),
        info=json.dumps(info, ensure_ascii=False) if info else None,
        is_part_new=d.get("is_new"),
    )

    await create_text_message(
        session,
        user_id=user.id,
        request_id=req.id,
        text=d["description"],
        direction=MessageDirection.inc,
    )
    if d.get("photo_ids"):
        files_meta = await _store_photos(cb.bot, d["photo_ids"])
        await create_media_message(
            session,
            user_id=user.id,
            request_id=req.id,
            files=files_meta,
            direction=MessageDirection.inc,
        )
    await cb.message.edit_text("✅ Заявка принята! Наш менеджер скоро свяжется с вами.")
    await state.clear()


@router.callback_query(AddRequestFSM.confirm, F.data == C.CB_REQ_CONFIRM_NO)
@router.callback_query(F.data == C.CB_REQ_CONFIRM_NO)
async def cancel_cb(cb: types.CallbackQuery, state: FSMContext):
    await cb.answer()
    await _cancel(cb.message, state)


async def _cancel(msg: types.Message, state: FSMContext):
    await state.clear()
    await msg.answer("🚫 Заявка отменена.", reply_markup=types.ReplyKeyboardRemove())


@router.message(StateFilter(AddRequestFSM.vin_confirm,
                            AddRequestFSM.photos,
                            AddRequestFSM.confirm))
async def need_inline(msg: types.Message, state: FSMContext):
    try:
        await msg.delete()
    except TelegramBadRequest:
        pass

    d = await state.get_data()
    st = await state.get_state()

    if st == AddRequestFSM.vin_confirm.state:
        kb = vin_confirm_kb()
        text = "Хотите ли вы сохранить машину в гараж? Пожалуйста используйте кнопки под сообщением."
    elif st == AddRequestFSM.photos.state:
        kb = kb_next()
        text = "Прикрепите фото или нажмите / введите «продолжить»."
    else:  # confirm
        kb = confirm_request_kb()
        text = "Подтвердите заявку, используя кнопки под сообщением."

    await send_or_edit_kb(msg, state, text=text, kb=kb, force_new=False)
