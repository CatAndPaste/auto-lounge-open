from aiogram.types import BotCommand
import bot.locale as L

CMDS = [
    BotCommand(command="start", description=L.CMD_START),
    BotCommand(command="new_request", description=L.CMD_NEW_REQUEST),
    BotCommand(command="requests", description=L.CMD_MY_REQUESTS),
    BotCommand(command="orders", description=L.CMD_MY_ORDERS),
    BotCommand(command="cars", description=L.CMD_MY_CARS),
    BotCommand(command="about",  description=L.CMD_HELP),
]

SHORT_DESC = L.DESC_SHORT
FULL_DESC = L.DESC
