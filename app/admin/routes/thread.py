import asyncio

from fastapi import APIRouter, Depends, Path, Query, Request, UploadFile, File, Form, HTTPException
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.responses import HTMLResponse, Response
from app.admin.routes.auth import get_admin
from app.admin.templates import templates
from app.admin.utils.bot import send_catalog, send_message, send_media, send_notification
from app.admin.utils.files import save_upload
from app.admin.utils.parsers import parse_offer_json
from app.common.db import get_session
from shared.models import User, Request as Req, Message, Order, RequestStatus, MessageDirection, MessageStatus
from shared.crud.message import get_messages_batch, get_message, mark_conversation_seen, create_offer_message, \
    create_text_message, create_media_message, update_message

router = APIRouter()

PAGE_SIZE = 20


@router.post("/chat/{user_id}/{req_id}/offer")
async def upload_offer(
        user_id: int = Path(..., ge=1),
        req_id: int = Path(..., ge=0),
        file: UploadFile = File(...),
        session: AsyncSession = Depends(get_session),
):
    raw = (await file.read()).decode()
    items = parse_offer_json(raw)

    msg = await create_offer_message(
        session,
        user_id=user_id,
        request_id=(None if req_id == 0 else req_id),
        items=items
    )

    user = await session.get(User, user_id)
    tg_id = user.telegram_id

    ok = await asyncio.to_thread(send_catalog, msg.id)

    return {}


@router.post("/chat/message/{msg_id}/seen")
async def mark_one_seen(msg_id: int,
                        session: AsyncSession = Depends(get_session),
                        admin: bool = Depends(get_admin)):
    stmt = (
        update(Message)
        .where(Message.id == msg_id)
        .values(is_seen=True)
    )
    await session.execute(stmt)
    await session.commit()
    return {"ok": True}


@router.get("/chat/message/{msg_id}", response_class=HTMLResponse)
async def chat_message_snippet(msg_id: int, request: Request,
                               session: AsyncSession = Depends(get_session)):
    msg = await get_message(session, message_id=msg_id)
    return templates.TemplateResponse(
        "chat/_message.html",
        {"m": msg, "request": request},
    )


@router.get(
    "/chat/{user_id}/{req_id}",
    response_class=HTMLResponse,
)
async def chat_page(
        request: Request,
        user_id: int = Path(..., ge=1),
        req_id: int = Path(..., ge=0),
        admin: bool = Depends(get_admin),
        session: AsyncSession = Depends(get_session),
):
    request_id = None if req_id == 0 else req_id

    user = await session.get(User, user_id)
    req = None
    if request_id:
        req = await session.get(
            Req,
            request_id,
            options=(
                selectinload(Req.car),
                selectinload(Req.orders)
                .selectinload(Order.ordered_items),
            ),
        )

    messages = await get_messages_batch(
        session,
        user_id=user_id,
        request_id=request_id,
        limit=PAGE_SIZE,
        offset=0,
    )
    has_more = len(messages) == PAGE_SIZE

    await mark_conversation_seen(session,
                                 user_id=user_id,
                                 request_id=request_id)

    return templates.TemplateResponse(
        "chat/thread.html",
        {
            "request": request,
            "active_page": "chats",
            "user": user,
            "req": req,
            "messages": messages,
            "user_id": user_id,
            "request_id": request_id,
            "page": 0,
            "page_size": PAGE_SIZE,
            "has_more": has_more,
            "RequestStatus": RequestStatus,
        },
    )


@router.get(
    "/chat/{user_id}/{req_id}/list",
    response_class=HTMLResponse,
)
async def chat_page_partial(
        request: Request,
        user_id: int = Path(..., ge=1),
        req_id: int = Path(..., ge=0),
        page: int = Query(1, ge=1),
        session: AsyncSession = Depends(get_session),
):
    request_id = None if req_id == 0 else req_id
    msgs = await get_messages_batch(
        session,
        user_id=user_id,
        request_id=request_id,
        limit=PAGE_SIZE,
        offset=page * PAGE_SIZE,
    )
    has_more = len(msgs) == PAGE_SIZE
    return templates.TemplateResponse(
        "chat/_message_batch.html",
        {
            "request": request,
            "messages": msgs,
            "page": page,
            "page_size": PAGE_SIZE,
            "user_id": user_id,
            "request_id": request_id,
            "has_more": has_more
        },
    )


@router.put("/chat/request/{req_id}/status")
async def change_request_status(
        req_id: int,
        status: str = Form(...),
        session: AsyncSession = Depends(get_session),
        admin: bool = Depends(get_admin),
):
    try:
        new_status = RequestStatus[status]
    except KeyError:
        raise HTTPException(400, detail="Unknown status")

    # — обновляем
    stmt = (
        update(Req)
        .where(Req.id == req_id)
        .values(status=new_status)
    )
    await session.execute(stmt)
    await session.commit()

    return {"ok": True, "status": new_status.value}


HEADER = "*Ответ менеджера*"


@router.post("/chat/{user_id}/{req_id}/send", status_code=204)
async def send_anything(
        request: Request,
        user_id: int = Path(..., ge=1),
        req_id: int = Path(..., ge=0),
        msg: str = Form("", description="Текст сообщения"),
        files: list[UploadFile] = File(default_factory=list),
        session: AsyncSession = Depends(get_session),
        admin: bool = Depends(get_admin),
):
    request_id = None if req_id == 0 else req_id
    files = [f for f in files if f.filename]

    if not msg.strip() and not files:
        raise HTTPException(422, "Невозможно отправить сообщение без текста и файлов")

    user: User = await session.get(User, user_id)
    if not user or not user.telegram_id:
        raise HTTPException(404, "У пользователя нет telegram_id")

    tg_id = user.telegram_id
    sent_ok = True

    if msg and not files:
        db_msg = await create_text_message(
            session,
            user_id=user_id,
            request_id=request_id,
            text=msg,
            direction=MessageDirection.out,
        )
        await session.commit()

        sent_ok = await asyncio.to_thread(
            send_notification,
            tg_id,
            HEADER + "\n\n" + msg,
            True
        )

        await update_message(
            session, db_msg,
            status=(MessageStatus.success if sent_ok else MessageStatus.api_error)
        )
    else:
        first = True
        for f in files:
            meta = save_upload(f)
            db_msg = await create_media_message(session,
                                                user_id=user_id,
                                                request_id=request_id,
                                                files=[meta],
                                                direction=MessageDirection.out,
                                                caption=msg if first else None)

            sent = send_media(
                tg_id,
                meta["file_path"],
                meta["file_type"],
                caption=HEADER + "\n\n" + msg if first else HEADER,
                use_markdown=True
            )
            await update_message(session, db_msg,
                                 status=MessageStatus.success if sent else MessageStatus.api_error)
            first = False

    await session.commit()
    return Response(status_code=204)
