from fastapi import FastAPI

from .auth import router as auth_router
from .chats import router as chats_router
from .websockets import router as websockets_router
from .misc import router as misc_router
from .thread import router as thread_router
from .orders import router as orders_router

from app.webapp.routes import router as webapp_router


def register_all_routers(app: FastAPI) -> None:
    app.include_router(auth_router)
    app.include_router(chats_router)
    app.include_router(thread_router)
    app.include_router(orders.router)
    app.include_router(misc_router)
    app.include_router(websockets_router, tags=["WebSocket"])

    app.include_router(webapp_router, tags=["WebApp"])
