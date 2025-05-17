from fastapi import APIRouter, Request, Depends, Query
from fastapi.responses import HTMLResponse

from app.admin.routes.auth import get_admin
from app.admin.templates import templates
from app.common.db import get_session
from sqlalchemy.ext.asyncio import AsyncSession

from shared.crud.message import get_conversations_list
from shared.schemas import ConversationPreview

router = APIRouter()


@router.get("/chats", response_class=HTMLResponse)
async def chats_page(request: Request,
                     admin: bool = Depends(get_admin),
                     session: AsyncSession = Depends(get_session)):
    previews = await get_conversations_list(session, limit=20, offset=0)
    return templates.TemplateResponse(
        "chats/chats.html",
        {
            "request": request,
            "active_page": "chats",
            "previews": previews,
        }
    )


@router.get("/chats/list", response_class=HTMLResponse)
async def chats_page_partial(
    request: Request,
    page: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session)
):
    page_size = 20
    previews = await get_conversations_list(
        session, limit=page_size, offset=page * page_size
    )
    return templates.TemplateResponse(
        "chats/_conversation_list.html",
        {
          "request": request,
          "previews": previews,
          "page": page,
          "page_size": page_size,
        }
    )


@router.get("/chat", response_class=HTMLResponse)
async def index(request: Request, admin: bool = Depends(get_admin)):
    return templates.TemplateResponse("chat.html", {"request": request})


"""@router.get("/chats", response_model=list[ConversationPreview])
async def list_conversations(
    page: int = Query(0, ge=0),
    admin: bool = Depends(get_admin),
    session: AsyncSession = Depends(get_session)
):
    page_size = 20
    previews = await get_conversations_list(
        session,
        limit=page_size,
        offset=page * page_size,
    )
    return previews"""
