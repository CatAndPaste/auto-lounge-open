from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Request, Form, HTTPException
from sqlalchemy import func, or_, select, String, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload
from starlette.responses import HTMLResponse

from app.admin.routes.auth import get_admin
from app.admin.templates import templates
from app.common.db import get_session
from shared.models import Order, Request as _Request, User, OrderStatus

router = APIRouter(prefix="/orders", tags=["orders"])

PAGE_SIZE = 20


async def _fetch_orders(session: AsyncSession, *, limit: int, offset: int, q: str | None = None) -> list[Order]:
    stmt = (
        select(Order)
        .options(joinedload(Order.request).joinedload(_Request.user), selectinload(Order.messages),
                 selectinload(Order.ordered_items), )
        .order_by(Order.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    if q:
        like = f"%{q.lower()}%"
        stmt = (
            stmt.join(_Request, Order.request)
            .where(
                or_(
                    func.cast(Order.id, String).ilike(like),
                    func.lower(func.coalesce(_Request.description, "")).ilike(like),
                )
            )
        )

    result = (await session.execute(stmt)).scalars().all()
    return result


@router.get("", response_class=HTMLResponse)
async def orders_page(
        request: Request,
        q: str | None = Query(default=None, description="Поисково запрос"),
        admin: bool = Depends(get_admin),
        session: AsyncSession = Depends(get_session),
):
    visible_statuses = [
        s for s in OrderStatus if s != OrderStatus.cancelled_by_client
    ]
    orders = await _fetch_orders(session, limit=PAGE_SIZE, offset=0, q=q)
    return templates.TemplateResponse(
        "orders/orders.html",
        {
            "request": request,
            "active_page": "orders",
            "orders": orders,
            "page": 0,
            "page_size": PAGE_SIZE,
            "has_more": len(orders) == PAGE_SIZE,
            "q": q or "",
            "statuses": visible_statuses,
        },
    )


@router.get("/list", response_class=HTMLResponse)
async def orders_list_partial(
        request: Request,
        page: int = Query(0, ge=0),
        q: str | None = Query(default=None),
        session: AsyncSession = Depends(get_session),
):
    visible_statuses = [
        s for s in OrderStatus if s != OrderStatus.cancelled_by_client
    ]
    offset = page * PAGE_SIZE
    orders = await _fetch_orders(session, limit=PAGE_SIZE, offset=offset, q=q)
    return templates.TemplateResponse(
        "orders/_order_list.html",
        {
            "request": request,
            "orders": orders,
            "page": page,
            "page_size": PAGE_SIZE,
            "has_more": len(orders) == PAGE_SIZE,
            "q": q or "",
            "statuses": visible_statuses,
        },
    )


@router.post("/{order_id}/status", response_class=HTMLResponse)
async def change_order_status(
        order_id: int,
        status: str = Form(...),
        session: AsyncSession = Depends(get_session),
        admin: bool = Depends(get_admin),
):
    try:
        new_status = OrderStatus[status]
    except KeyError:
        raise HTTPException(400, "Bad status value")

    await session.execute(
        update(Order)
        .where(Order.id == order_id)
        .values(status=new_status, updated_at=datetime.utcnow())
    )
    await session.commit()

    return HTMLResponse(
        f"<span class='status-chip'>{new_status.value}</span>"
    )
