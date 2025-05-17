from aiohttp import web
from .admin import routes as admin_routes
from .misc import routes as misc_routes


def setup_routes(app: web.Application) -> None:
    app.add_routes(admin_routes)
    app.add_routes(misc_routes)
