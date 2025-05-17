import os, asyncio, logging
from asyncio import sleep

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import BotCommandScopeDefault
from aiohttp import web
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.commands import CMDS, SHORT_DESC, FULL_DESC
from bot.config import settings
from bot.db import async_session_maker
from bot.handlers import register_all_handlers
from bot.internal import setup_routes
from bot.internal.middleware import admin_token_mw
from bot.listeners.ord_listener import order_listener
from bot.middleware.session_middleware import DBSessionMiddleware
from bot.middleware.user_middleware import UserMiddleware
from bot.loader import app, bot, dp, logger
from bot.utils.triggers import init_triggers_pg
from shared.models import BotMeta

# uvloop doesn't support Windows
# (for dev purposes)
try:
    import uvloop
except ImportError:
    uvloop = None
    pass

# order.status -> delivered -> "..." (bool)
# user / admin notifications

# ========
# aiogram
# ========

# adding middleware to bot updates
dp.update.outer_middleware(DBSessionMiddleware())
dp.update.outer_middleware(UserMiddleware())

# registering handlers
register_all_handlers(dp)

# ========
# aiohttp
# ========

# admin rpc token check
app.middlewares.append(admin_token_mw)
# adding internal routes
setup_routes(app)
# aiogram webhook-handler
SimpleRequestHandler(dp, bot).register(app, path=settings.bot_webhook_path)


# private
async def _set_webhook():
    backoff = 5
    while True:
        try:
            await bot.set_webhook(f"https://{settings.bot_webhook_host}{settings.bot_webhook_prefix}"
                                  f"{settings.bot_webhook_path}",
                                  drop_pending_updates=False)
            logger.info(f"Webhook set to {settings.bot_webhook_host}{settings.bot_webhook_prefix}"
                        f"{settings.bot_webhook_path}")
            break
        except TelegramBadRequest as e:
            logger.warning(f"Can't set Telegram webhook ({e}). Retry in {backoff} seconds")
        except Exception as e:
            logger.exception(f"Unexpected error on set_webhook: {e}")

        await sleep(backoff)
        backoff = min(backoff * 2, 300)


# public helpers
async def sync_bot_info(session: AsyncSession):
    row = (await session.execute(select(BotMeta))).scalars().first()
    try:
        me = await bot.get_me()
        if not row:
            row = BotMeta(
                bot_id=me.id,
                username=me.username,
                first_name=me.first_name,
                is_active=True
            )
            logger.info(f"Bot id: {me.id} {me.first_name} (@{me.username})")
        else:
            row.bot_id = me.id
            row.username = me.username
            row.first_name = me.first_name
            row.is_active = True
    except Exception as e:
        logger.error(f"Couldn't get bot info: {e}")
        if not row:
            row = BotMeta(
                is_active=False
            )
        else:
            row.bot_id = None
            row.username = None
            row.first_name = None
            row.is_active = False
    session.add(row)
    await session.commit()
    await session.refresh(row)
    if not row.is_active:
        logger.error("Seems like Bot is down!")


async def heartbeat(stop: asyncio.Event):
    while not stop.is_set():
        try:
            async with async_session_maker() as s:
                await sync_bot_info(s)
        except Exception as e:
            logger.warning("Heartbeat error: %s", e)
        await asyncio.sleep(60)


async def start_listeners():
    # orders / requests
    app["ord_stop"] = asyncio.Event()
    app["ord_task"] = asyncio.create_task(order_listener(app["ord_stop"]))


async def stop_listeners():
    app["ord_stop"].set()
    await app["ord_task"]


async def set_bot_meta():
    await bot.set_my_commands(CMDS, scope=BotCommandScopeDefault())
    await bot.set_my_short_description(SHORT_DESC)
    await bot.set_my_description(FULL_DESC)


# lifespan
async def on_startup(_):
    # bot
    await _set_webhook()
    await set_bot_meta()
    async with async_session_maker() as session:  # type: AsyncSession
        await sync_bot_info(session)

    app["hb_stop"] = asyncio.Event()
    app["hb_task"] = asyncio.create_task(heartbeat(app["hb_stop"]))
    # DB Triggers
    try:
        await init_triggers_pg(settings)
        logger.info("Instance triggers created successfully")
    except Exception as e:
        logger.error(f"Error while creating trigger for instances: {e}")
    # listeners
    await start_listeners()
    logger.info("Bot started")


async def on_shutdown(_):
    app["hb_stop"].set()
    await app["hb_task"]
    async with async_session_maker() as s:
        row = (await s.execute(select(BotMeta))).scalars().first()
        if row:
            row.is_active = False
            await s.commit()
    await stop_listeners()
    await bot.delete_webhook()
    await bot.session.close()
    logger.info("Bot stopped")


setup_application(app, dp, bot=bot)
app.on_startup.append(on_startup)
app.on_shutdown.append(on_shutdown)


if __name__ == "__main__":
    if uvloop is not None:
        asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
    else:
        logger.warning("uvloop is not available!")
    web.run_app(app, host="0.0.0.0", port=settings.bot_webhook_port)
