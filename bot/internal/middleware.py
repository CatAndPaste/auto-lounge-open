import os
from aiohttp import web

from bot.config import settings


@web.middleware
async def admin_token_mw(request: web.Request, handler):
    if request.path.startswith("/admin/"):
        hdr = request.headers.get("X-Admin-Token", "")
        if hdr != settings.admin_rpc_secret:
            return web.json_response(
                {"status": "error", "detail": "unauthorized"},
                status=401,
            )
    return await handler(request)
