from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp import web

from bot.config import settings
from bot.db import async_session_maker
from bot.integrations.vin_service import VINService
from shared.logger import get_logger

# logger
logger = get_logger(__name__)

# deps
storage = MemoryStorage()
bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN))
dp = Dispatcher(storage=storage)
app = web.Application()

# API
vin_service = VINService(settings.vin_partner_id, settings.vin_secret, async_session_maker)


__all__ = (
    "logger",
    "bot",
    "dp",
    "app",
    "vin_service"
)
