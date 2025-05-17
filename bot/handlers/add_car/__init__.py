from aiogram import Router
from aiogram.fsm.state import StatesGroup, State


class AddCarFSM(StatesGroup):
    vin = State()
    confirm_auto = State()

    brand = State()
    model = State()
    year = State()
    plate = State()

    confirm_manual = State()
