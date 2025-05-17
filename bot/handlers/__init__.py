from aiogram import Dispatcher
from .add_car.form import router as add_car_router
from .requests.form import router as request_router
from .requests.message_fsm import router as message_fsm_router
from .requests.list import router as list_router
from . import cars, menu, message, orders


def register_all_handlers(dp: Dispatcher):
    # fsm first
    dp.include_router(add_car_router)
    dp.include_router(request_router)
    dp.include_router(message_fsm_router)
    dp.include_router(list_router)
    dp.include_router(orders.router)
    # menus second
    dp.include_router(cars.router)
    dp.include_router(menu.router)
    # messages at the end
    dp.include_router(message.router)
