from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from fastapi.staticfiles import StaticFiles

from app.admin.lifespan import lifespan
from app.admin.routes import register_all_routers
from app.common.config import settings

# initialize templates
import app.admin.templates

admin_app = FastAPI(title="FastAPI Chat", lifespan=lifespan)


admin_app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    https_only=True,
    same_site="strict",
    max_age=14 * 24 * 60 * 60,  # 2 weeks
    session_cookie="z-dashboard"
)


admin_app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOW_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем статические файлы и шаблоны
admin_app.mount("/static", StaticFiles(directory="app/static"), name="static")


# Подключаем маршруты REST/WebSocket
register_all_routers(admin_app)
