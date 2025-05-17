from __future__ import annotations

import http
import json
import os
from typing import List, Tuple

from fastapi import (
    APIRouter, Depends, HTTPException, Path, Request, status
)
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi.security.http import HTTPBase, HTTPAuthorizationCredentials

from telegram_webapp_auth.auth import TelegramAuthenticator, generate_secret_key
from telegram_webapp_auth.errors import InvalidInitDataError

from app.admin.templates import templates
from app.admin.utils.bot import send_notification
from app.common.config import settings
from app.common.db import get_session
from shared.models import (
    Offer, OfferItem, User, Request as _Request, Order, OrderItem,
    Message, MessageDirection, MessageType, MessageStatus, OrderStatus, RequestStatus, BotMeta
)
from shared.schemas import OrderIn, OrderItemIn
from shared.crud.user import get_or_create_user

router = APIRouter(prefix="/webapp", tags=["telegram-webapp"])

auth_scheme = HTTPBase(auto_error=False, scheme="tma")
secret_key = generate_secret_key(settings.bot_token)
auth = TelegramAuthenticator(secret_key)


async def validate_init_data(
        raw_token: str,
        session: AsyncSession
) -> User:
    init_data = auth.validate(raw_token)
    if not init_data.user:
        raise InvalidInitDataError("No user inside initData")

    tg_user = init_data.user
    user, _ = await get_or_create_user(
        session,
        telegram_id=tg_user.id,
        defaults=dict(full_name=f"{tg_user.first_name} {tg_user.last_name or ''}".strip())
    )
    return user


async def current_user(
        creds: HTTPAuthorizationCredentials = Depends(auth_scheme),
        session: AsyncSession = Depends(get_session),
) -> User:
    print(creds)
    if not creds or creds.scheme.lower() != "tma":
        raise HTTPException(status_code=http.HTTPStatus.FORBIDDEN)

    try:
        return await validate_init_data(creds.credentials, session)
    except InvalidInitDataError:
        raise HTTPException(status_code=http.HTTPStatus.FORBIDDEN)


@router.get("/offer/{offer_id}", response_class=HTMLResponse)
async def catalog_page(
        request: Request,
        offer_id: int = Path(..., gt=0),
        session: AsyncSession = Depends(get_session),
):
    meta: BotMeta | None = await session.scalar(select(BotMeta))

    try:
        offer: Offer = (
            await session.scalar(
                select(Offer)
                .options(selectinload(Offer.items))
                .where(Offer.id == offer_id)
            )
        )
    except NoResultFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Offer not found"
        )

    if offer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Offer not found"
        )

    items_payload = [
        {
            "id": it.id,
            "title": it.title,
            "brand": it.brand or "",
            "price": it.price or 0,
            "available": it.stock or 0,
            "delivery": it.delivery,
            "country": it.country
        }
        for it in offer.items
    ]

    return templates.TemplateResponse(
        "webapp/catalog.html",
        {
            "request": request,
            "offer_id": offer.id,
            "items": items_payload,
            "bot_name": f"@{meta.username}" if meta else ""  # TODO: else settings.bot_name,
        },
    )


@router.post("/order", response_class=JSONResponse)
async def create_order(
        payload: OrderIn,
        user: User = Depends(current_user),
        session: AsyncSession = Depends(get_session),
):
    offer: Offer | None = (
        await session.scalar(
            select(Offer)
            .options(
                selectinload(Offer.items),
                selectinload(Offer.message).selectinload(Message.request),
            )
            .where(Offer.id == payload.offer_id)
        )
    )
    if offer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Offer not found")

    allowed = {i.id for i in offer.items}
    items_to_add: list[tuple[OfferItem, int]] = []
    for dto in payload.items:
        if dto.item_id not in allowed:
            raise HTTPException(400, f"Item {dto.item_id} not in offer")
        item = next(i for i in offer.items if i.id == dto.item_id)
        if not (0 < dto.quantity <= (item.stock or 0)):
            raise HTTPException(400, f"Bad quantity for item {dto.item_id}")
        items_to_add.append((item, dto.quantity))
    if not items_to_add:
        raise HTTPException(400, "Empty order")

    req_id: int | None = None
    if offer.message and offer.message.request_id:
        if offer.message.request.user_id != user.id:
            raise HTTPException(403, "Foreign request")
        req_id = offer.message.request_id

    total = sum((it.price or 0) * q for it, q in items_to_add)
    order = Order(request_id=req_id, status=OrderStatus.in_transit, total_price=total)
    session.add(order)
    await session.flush()

    for it, q in items_to_add:
        session.add(
            OrderItem(
                order_id=order.id,
                name=it.title,
                supplier_name=it.brand,
                price=it.price or 0.0,
                quantity=q,
            )
        )

    pretty_items = "\n".join(f"{it.title or '-'} | {it.brand or '-'} x{q}" for it, q in items_to_add)
    session.add(
        Message(
            user_id=user.id,
            request_id=req_id,
            order_id=order.id,
            direction=MessageDirection.inc,
            type=MessageType.text,
            status=MessageStatus.success,
            content=f"Пользователь оформил заказ #{order.id} на {total:,.0f}₽:\n{pretty_items}",
        )
    )

    await session.commit()

    req_part = f" по вашей заявке №{offer.message.request.num}" if req_id else ""
    send_notification(
        user.telegram_id,
        f"✅ Заказ №{order.id}{req_part} на сумму {total:,.0f} ₽ создан:\n{pretty_items}\n\nНаш менеджер скоро свяжется с вами!",
    )

    return JSONResponse({"ok": True, "order_id": order.id})
