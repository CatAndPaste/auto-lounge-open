from typing import Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.models import (
    User, Offer, OfferItem, Message,
    Order, OrderStatus, OrderItem
)


class OrderCreateError(RuntimeError):
    """Generic error upon new order creation"""


async def create_order_from_webapp(
        session: AsyncSession,
        *,
        telegram_user_id: int,
        offer_id: int,
        items: Sequence[dict],  # [{item_id: int, quantity: int}, ...]
) -> Order:
    """
    Creates Order from webapp data
    Raises OrderCreateError
    """
    user: User | None = await session.scalar(
        select(User).where(User.telegram_id == telegram_user_id)
    )
    if not user:
        raise OrderCreateError("Пользователь не найден")

    owner_id: int | None = await session.scalar(
        select(Message.user_id)
        .join(Offer, Offer.message_id == Message.id)
        .where(Offer.id == offer_id)
    )
    if owner_id != user.id:
        raise OrderCreateError("Каталог не принадлежит пользователю")

    offer_items = await session.execute(
        select(OfferItem).where(OfferItem.offer_id == offer_id)
    )
    offer_items_map: dict[int, OfferItem] = {
        it.id: it for it in offer_items.scalars().all()
    }

    order = Order(
        request_id=offer_id,
        status=OrderStatus.pending
    )
    session.add(order)
    await session.flush()

    for ent in items:
        item_id = int(ent["item_id"])
        quantity = max(1, int(ent["quantity"]))

        offer_item = offer_items_map.get(item_id)
        if not offer_item:
            raise OrderCreateError(f"Позиция {item_id} не найдена")

        session.add(
            OrderItem(
                order_id=order.id,
                name=offer_item.title,
                article_number=None,
                supplier_name=offer_item.brand,
                price=offer_item.price or 0,
                quantity=quantity,
                selected=True
            )
        )

    await session.commit()
    return order
