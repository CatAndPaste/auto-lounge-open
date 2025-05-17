import os

import requests

from app.common.config import settings
from shared.models import FileType

BOT_URL = os.getenv("BOT_URL", "http://bot:8001")

HEADERS = {"X-Admin-Token": settings.admin_rpc_secret}


def send_notification(user_id: int, text: str, use_markdown=False) -> bool:
    """
    POST /admin/send_message
    """
    url = f"{BOT_URL}/admin/send_message"
    payload = {"user_id": user_id, "text": text, "use_markdown": use_markdown}
    try:
        resp = requests.post(url, json=payload, headers=HEADERS, timeout=5)
        resp.raise_for_status()
    except Exception as e:
        print(f"Ошибка при запросе к боту {url}: {e}")
        return False

    data = resp.json()
    return data.get("status") == "ok"


def send_message(user_id: int, text: str) -> bool:
    """
    POST /admin/send_message
    """
    url = f"{BOT_URL}/admin/send_message"
    payload = {"user_id": user_id, "text": text, "use_markdown": False}
    try:
        resp = requests.post(url, json=payload, headers=HEADERS, timeout=5)
        resp.raise_for_status()
    except Exception as e:
        print(f"Ошибка при запросе к боту {url}: {e}")
        return False

    data = resp.json()
    return data.get("status") == "ok"


def send_catalog(msg_id: int) -> bool:
    return requests.post(f"{BOT_URL}/admin/send_catalog/{msg_id}", headers=HEADERS, timeout=10).json().get("status") == "ok"


def send_media(user_id: int, file_path: str, ftype: FileType,
               caption: str | None = None, use_markdown=True) -> bool:
    url = f"{BOT_URL}/admin/send_media"
    payload = {
        "user_id": user_id,
        "file_path": file_path,
        "file_type": ftype.value,
        "caption": caption,
        "parse_md": use_markdown
    }
    try:
        r = requests.post(url, json=payload, headers=HEADERS, timeout=15)
        r.raise_for_status()
        return r.json().get("status") == "ok"
    except Exception as e:
        print(f"Ошибка при запросе к боту {url}: {e}")
        return False
