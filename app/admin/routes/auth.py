import random
from datetime import timedelta, datetime
from secrets import randbelow

import bcrypt

from fastapi import APIRouter, Request, Form, HTTPException, Depends
from sqlalchemy import select
from starlette.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.templates import templates
from app.admin.utils.bot import send_notification
from app.common.db import get_session
from shared.crud.staff import get_staff
from shared.models import Staff, BotMeta

router = APIRouter()

CODE_TTL = timedelta(minutes=30)
MAX_2FA_TRIES = 3
GENERIC_ERROR = "Неверные данные!"


def create_code() -> str:
    return f"{randbelow(1_000_000):06d}"


def get_admin(request: Request):
    if not request.session.get("admin_authenticated"):
        raise HTTPException(status_code=403, detail="Вы не авторизованы")
    return True


@router.get("/login", response_class=HTMLResponse)
async def admin_login_get(request: Request):
    if request.session.get("admin_authenticated"):
        return RedirectResponse(url="/", status_code=302)
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@router.post("/login", response_class=HTMLResponse)
async def admin_login_post(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    session: AsyncSession = Depends(get_session),
):
    staff = await get_staff(session, username=username)
    if staff is None or not staff.verify_password(password):
        template = "partial/login_form.html" if request.headers.get("HX-Request") else "login.html"
        return templates.TemplateResponse(template, {"request": request, "error": GENERIC_ERROR})

    code = create_code()
    ok = send_notification(staff.user.telegram_id,
                             f"Ваш код подтверждения: `{code}`\nПопытка авторизоваться в админ-панель.",
                             use_markdown=True
                             )
    if not ok:
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Не удалось отправить 2FA-код"
        })

    request.session.clear()
    request.session["2fa"] = {
        "hash": bcrypt.hashpw(code.encode(), bcrypt.gensalt()).decode(),
        "exp": (datetime.utcnow() + CODE_TTL).isoformat(),
        "tries": 0,
        "uid": staff.id
    }
    return templates.TemplateResponse("partial/2fa_form.html", {"request": request, "error": None})


@router.post("/2fa", response_class=HTMLResponse)
async def twofa_post(request: Request, code: str = Form(...)):
    rec = request.session.get("2fa")
    if not rec:
        raise HTTPException(400, "Сессия 2FA истекла")

    if datetime.utcnow() > datetime.fromisoformat(rec["exp"]):
        request.session.clear()
        return templates.TemplateResponse("partial/2fa_form.html", {"request": request, "error": "Код просрочен"})

    if rec["tries"] >= MAX_2FA_TRIES:
        request.session.clear()
        return templates.TemplateResponse("partial/login_form.html", {"request": request, "error": GENERIC_ERROR})

    if not bcrypt.checkpw(code.encode(), rec["hash"].encode()):
        rec["tries"] += 1
        request.session["2fa"] = rec
        return templates.TemplateResponse("partial/2fa_form.html", {"request": request, "error": GENERIC_ERROR})

    uid = rec["uid"]
    request.session.clear()
    request.session.update({
        "admin_authenticated": True,
        "staff_id": uid
    })

    resp = HTMLResponse("OK")
    resp.headers["HX-Redirect"] = "/"
    return resp


@router.get("/logout")
async def admin_logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=302)


# Status page:
@router.get("/", response_class=HTMLResponse)
async def admin_dashboard(
    request: Request,
    admin: bool = Depends(get_admin),
    session: AsyncSession = Depends(get_session),
):
    meta: BotMeta | None = await session.scalar(select(BotMeta))
    return templates.TemplateResponse(
        "status.html",
        {
            "request": request,
            "active_page": "status",
            "meta": meta,
        },
    )
