import http
import os

from fastapi import Depends, HTTPException
from fastapi.security.http import HTTPBase, HTTPAuthorizationCredentials

from telegram_webapp_auth.auth import TelegramAuthenticator, WebAppUser, generate_secret_key
from telegram_webapp_auth.errors import InvalidInitDataError

from app.common.config import settings


def get_telegram_authenticator() -> TelegramAuthenticator:
    secret_key = generate_secret_key(settings.bot_token)
    return TelegramAuthenticator(secret_key)