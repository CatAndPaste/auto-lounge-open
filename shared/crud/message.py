from typing import Optional, Tuple, List, Dict, Any
from sqlalchemy.orm import selectinload, aliased
from sqlalchemy import select, update, and_
from sqlalchemy.ext.asyncio import AsyncSession
from shared.schemas import ConversationPreview

from shared.models import User, Request, Message, MessageType, MessageDirection, MessageFile, Offer, OfferItem, \
    MessageStatus, FileType, Order


async def _resolve_request_id(
    session: AsyncSession,
    request_id: Optional[int],
    order_id:   Optional[int],
) -> Optional[int]:
    """
    Возвращает request_id:
    • если явно передан — используем его;
    • если None, а order_id задан – берём из Order;
    • иначе None.
    """
    if request_id is not None or order_id is None:
        return request_id

    row = await session.scalar(
        select(Order.request_id).where(Order.id == order_id)
    )
    return row


async def get_message(
    session: AsyncSession,
    *,
    message_id: int
) -> Optional[Message]:
    q = (
        select(Message)
        .where(Message.id == message_id)
        .options(
            selectinload(Message.user),
            selectinload(Message.order),
            selectinload(Message.request),
            selectinload(Message.files),
            selectinload(Message.catalog)
        )
    )
    result = await session.execute(q)
    return result.scalars().first()


async def update_message(
    session: AsyncSession,
    msg: Message,
    **fields
) -> Tuple[Message, bool]:
    updated = False
    for name, val in fields.items():
        if hasattr(msg, name) and getattr(msg, name) != val:
            setattr(msg, name, val)
            updated = True
    if updated:
        await session.commit()
    return msg, updated


async def create_text_message(
    session: AsyncSession,
    *,
    user_id: int,
    request_id: Optional[int] = None,
    order_id: Optional[int] = None,
    text: str,
    status: MessageStatus = MessageStatus.incoming,
    direction: MessageDirection = MessageDirection.out
) -> Message:
    request_id = await _resolve_request_id(session, request_id, order_id)

    msg = Message(
        user_id=user_id,
        request_id=request_id,
        order_id=order_id,
        direction=direction,
        type=MessageType.text,
        status=status,
        content=text,
        is_seen=False
    )
    session.add(msg)
    await session.commit()
    return msg


async def create_notification_message(
    session: AsyncSession,
    *,
    user_id: int,
    request_id: Optional[int],
    text: str
) -> Message:
    return await create_text_message(
        session,
        user_id=user_id,
        request_id=request_id,
        text=text,
        direction=MessageDirection.system
    )


async def create_media_message(
    session: AsyncSession,
    *,
    user_id: int,
    request_id: Optional[int] = None,
    order_id: Optional[int] = None,
    files: List[Dict[str, Any]],
    direction: MessageDirection = MessageDirection.out,
    status: MessageStatus = MessageStatus.incoming,
    caption: Optional[str] = None
) -> Message:
    """
    files:
        {
            "file_path": "123.jpg",
            "file_url":  "https://zapchasti.tinypaws.space/media/123.jpg",
            "name":      "123.jpg",
            "mime":      "image/jpeg",
            "file_type": FileType.image,
            "size":      None,
        }
    """
    request_id = await _resolve_request_id(session, request_id, order_id)

    msg = Message(
        user_id=user_id,
        request_id=request_id,
        order_id=order_id,
        direction=direction,
        type=MessageType.media,
        status=status,
        content=caption,
        is_seen=False,
    )
    session.add(msg)
    await session.flush()

    for f in files:
        mf = MessageFile(
            message_id=msg.id,
            file_type=f.get("file_type", FileType.image),
            name=f["name"],
            mime=f["mime"],
            file_path=f["file_path"],
            file_url=f["file_url"],
            size=f.get("size"),
        )
        session.add(mf)

    await session.commit()
    return msg


async def create_offer_message(
    session: AsyncSession,
    *,
    user_id: int,
    request_id: Optional[int],
    items: List[dict],
    status: MessageStatus = MessageStatus.success,
    direction: MessageDirection = MessageDirection.out
) -> Message:
    msg = Message(
        user_id=user_id,
        request_id=request_id,
        direction=direction,
        type=MessageType.catalog,
        status=status,
        is_seen=True,
    )
    session.add(msg)
    await session.flush()

    offer = Offer(message_id=msg.id)
    session.add(offer)
    await session.flush()

    for it in items:
        oi = OfferItem(
            offer_id=offer.id,
            title=it["title"],
            brand=it.get("brand"),
            price=it.get("price"),
            stock=it.get("stock"),
            delivery=it.get("delivery"),
            country=it.get("country")
        )
        session.add(oi)

    await session.commit()
    return msg


async def get_conversations_list(
    session: AsyncSession,
    *,
    limit: int = 20,
    offset: int = 0,
) -> List[ConversationPreview]:
    latest_q = (
        select(Message)
        .distinct(Message.user_id, Message.request_id)
        .order_by(
            Message.user_id,
            Message.request_id,
            Message.created_at.desc()
        )
        .subquery()
    )
    latest_msg = aliased(Message, latest_q)

    q = (
        select(latest_msg, User, Request)
        .join(User, User.id == latest_msg.user_id)
        .outerjoin(Request, Request.id == latest_msg.request_id)
        .order_by(latest_msg.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    rows = await session.execute(q)

    previews: List[ConversationPreview] = []
    for msg, user, req in rows:
        previews.append(
            ConversationPreview(
                conv_key=(msg.user_id, msg.request_id),
                user_id=user.id,
                user_name=user.full_name or str(user.telegram_id),
                request_id=(req.id if req else None),
                request_status=(req.status.value if req else None),
                last_message_id=msg.id,
                last_message_type=msg.type.value,
                last_message_time=msg.created_at,
                last_message_text=(
                    msg.content
                    if msg.type in {MessageType.text, MessageType.notification}
                    else None
                ),
                unseen=not msg.is_seen,
            )
        )

    return previews


async def get_messages_batch(
    session: AsyncSession,
    *,
    user_id: int,
    request_id: int | None,
    limit: int,
    offset: int,
) -> list[Message]:
    q = (
        select(Message)
        .where(Message.user_id == user_id)
        .where(
            Message.request_id == request_id
            if request_id is not None
            else Message.request_id.is_(None)
        )
        .order_by(Message.created_at.desc())
        .limit(limit)
        .offset(offset)
        .options(selectinload(Message.files))
    )
    rows = await session.execute(q)
    return list(reversed(rows.scalars().all()))


async def mark_conversation_seen(
    session: AsyncSession,
    *,
    user_id: int,
    request_id: int | None,
) -> None:
    q = (
        update(Message)
        .where(
            Message.user_id == user_id,
            and_(
                Message.request_id == request_id
                if request_id is not None
                else Message.request_id.is_(None)
            ),
            Message.is_seen.is_(False),
        )
        .values(is_seen=True)
    )
    await session.execute(q)
    await session.commit()
