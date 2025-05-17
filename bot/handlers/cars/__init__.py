from aiogram import Router, F, types
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
import bot.locale as L
import bot.constants as C

from bot.handlers.add_car.form import start_car_form
from shared.models import Car, User
from bot.keyboards.cars import garage_kb, GarageCB, PER_PAGE, CarViewCB, car_card_kb, CarDelCB, after_add_kb, CarEditCB
from shared.utils import stringify

router = Router(name="garage")


# list
@router.callback_query(F.data == C.MENU_MY_CARS)
async def garage_root(cb: types.CallbackQuery, session: AsyncSession, user: User):
    await cb.answer()
    await _show_page(cb.message, session, user.id, page=0)


@router.callback_query(GarageCB.filter())
async def garage_page(cb: types.CallbackQuery,
                      callback_data: GarageCB,
                      session: AsyncSession,
                      user: User):
    await cb.answer()
    await _show_page(cb.message, session, user.id, page=callback_data.page)


# page

async def _show_page(msg: types.Message,
                     session: AsyncSession,
                     user_id: int,
                     page: int):
    total: int = await session.scalar(
        select(func.count()).select_from(
            select(Car.id).where(Car.user_id == user_id).subquery()
        )
    )

    cars = await session.execute(
        select(Car)
        .where(Car.user_id == user_id)
        .order_by(Car.created_at.desc())
        .offset(page * PER_PAGE)
        .limit(PER_PAGE)
    )
    cars = cars.scalars().all()

    text = L.MSG_GARAGE_EMPTY if total == 0 else L.MSG_GARAGE_TITLE
    try:
        await msg.edit_text(
            text,
            reply_markup=garage_kb(page, total, list(cars)).as_markup()
        )
    except Exception as e:
        await msg.answer(
            text,
            reply_markup=garage_kb(page, total, list(cars)).as_markup()
        )


# edit
def car_full_text(car: Car) -> str:
    return stringify(L.TEMPLATE_CAR_DETAILS,
                     name=f"{car.brand or ''} {car.model or ''}", vin=car.vin,
                     year=car.year or '-', plate=car.plate_number or '-',
                     date=car.created_at)


@router.callback_query(CarViewCB.filter())
async def view_car(cb: types.CallbackQuery,
                   callback_data: CarViewCB,
                   session: AsyncSession,
                   user: User):
    await cb.answer()
    car: Car | None = await session.get(Car, callback_data.car_id)
    if not car or car.user_id != user.id:
        return await cb.message.answer(L.MSG_CAR_NOT_FOUND)

    await cb.message.answer(
        car_full_text(car),
        reply_markup=car_card_kb(car.id).as_markup(),
        parse_mode="Markdown"
    )


@router.callback_query(CarDelCB.filter())
async def del_car(cb: types.CallbackQuery,
                  callback_data: CarDelCB,
                  session: AsyncSession,
                  user: User):
    await cb.answer()
    q = delete(Car).where(Car.id == callback_data.car_id, Car.user_id == user.id)
    await session.execute(q)
    await session.commit()
    await cb.message.edit_text(L.MSG_CAR_DELETED)


@router.callback_query(CarEditCB.filter())
async def edit_car(cb: types.CallbackQuery,
                   callback_data: CarEditCB,
                   session: AsyncSession,
                   state: FSMContext,
                   user: User):
    await cb.answer()
    car: Car | None = await session.get(Car, callback_data.car_id)
    if not car or car.user_id != user.id:
        return await cb.message.answer(L.MSG_CAR_NOT_FOUND)

    data = {
        "car_id": car.id,
        "brand": car.brand,
        "model": car.model,
        "year": str(car.year) if car.year else None,
        "plate": car.plate_number,
    }

    async def _on_finish(_, st: FSMContext, session: AsyncSession):
        d = await st.get_data()

        car_id = d["car_id"]
        car_to_upd: Car | None = await session.get(Car, car_id)
        car_to_upd.brand = d.get("brand")
        car_to_upd.model = d.get("model")
        car_to_upd.year = int(d["year"]) if d.get("year") else None
        car_to_upd.plate_number = d.get("plate")
        await session.commit()
        msg = await cb.message.answer(
            L.MSG_CHANGES_SAVED,
            reply_markup=types.ReplyKeyboardRemove()
        )
        try:
            await msg.edit_reply_markup(reply_markup=after_add_kb().as_markup())
        except Exception:
            pass
        await st.clear()

    await start_car_form(cb.message, state, session, user,
                         prev_data=data,
                         vin_required=False,
                         on_finish=_on_finish)
