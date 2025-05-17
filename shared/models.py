from enum import unique

from sqlalchemy import String, Integer, ForeignKey, Boolean, DateTime, Float, Text, Enum, BigInteger, UniqueConstraint, \
    Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
import enum
from typing import Optional, List
from passlib.hash import bcrypt

from shared.database import Base


# ========
# Enums
# ========
class RequestStatus(enum.Enum):
    pending = "ожидает"
    in_progress = "в работе"
    completed = "завершена"
    cancelled = "отменена"
    cancelled_by_client = "отменена клиентом"


class OrderStatus(enum.Enum):
    pending = "ожидает оплаты"
    paid = "оплачен"
    in_transit = "в пути"
    delivered = "доставлен"
    cancelled = "отменён"
    cancelled_by_client = "отменён клиентом"
    delayed = "задерживается"


class MessageDirection(enum.Enum):
    inc = "inc"
    out = "out"
    sys = "sys"


class MessageType(enum.Enum):
    text = "text"
    media = "media"
    catalog = "catalog"
    notification = "notification"


class MessageStatus(enum.Enum):
    incoming = "in"             # if message is going into the system, do nothing
    pending = "pending"         # just added, haven't been sent
    internal_error = "ierror"   # if bot is unavailable
    api_error = "error"         # Telegram API error
    success = "ok"


class StaffRole(enum.Enum):
    admin = "admin"
    manager = "manager"


class FileType(enum.Enum):
    image = "image"  # stickers / images
    video = "video"
    audio = "audio"
    other = "other"  # document or other


# ========
# Models
# ========
class User(Base):
    __tablename__ = "users"

    # automated
    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    full_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    # info
    phone_number: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    # staff notes
    staff_nickname: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    staff_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # misc
    agreed_to_eula: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    # unused
    is_friend: Mapped[bool] = mapped_column(Boolean, default=False)
    # relations
    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    cars: Mapped[List["Car"]] = relationship(
        "Car",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    requests: Mapped[List["Request"]] = relationship(
        "Request",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    staff: Mapped[Optional["Staff"]] = relationship(
        "Staff",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # shortcuts
    # (user.is_staff -> bool)
    @property
    def is_staff(self) -> bool:
        return self.staff is not None


class Car(Base):
    __tablename__ = "cars"

    # auto
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    user: Mapped[Optional["User"]] = relationship("User", back_populates="cars")
    # info
    vin: Mapped[str] = mapped_column(String)
    plate_number: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    brand: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    model: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    year: Mapped[Optional[str]] = mapped_column(Integer, nullable=True)
    info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # misc
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    # relations
    requests: Mapped[List["Request"]] = relationship(
        "Request",
        back_populates="car",
        cascade="all, delete-orphan",
    )


class Request(Base):
    __tablename__ = "requests"

    # automated
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    user: Mapped[Optional["User"]] = relationship("User", back_populates="requests")
    car_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cars.id"), nullable=True)
    car: Mapped[Optional["Car"]] = relationship("Car", back_populates="requests")
    num: Mapped[int] = mapped_column(Integer)
    # info
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[RequestStatus] = mapped_column(Enum(RequestStatus), default=RequestStatus.pending)
    info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    # unused
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    is_part_new: Mapped[Optional[bool]] = mapped_column(Boolean, default=None, nullable=True)  # None -> doesn't matter
    source: Mapped[str] = mapped_column(String, default="telegram")
    # relations
    orders: Mapped[List["Order"]] = relationship(
        "Order",
        back_populates="request",
        cascade="all, delete-orphan",
    )
    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="request",
        cascade="all, delete-orphan",
    )


class Order(Base):
    __tablename__ = "orders"

    # automated
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("requests.id", ondelete="CASCADE"), index=True, nullable=True)
    request: Mapped[Optional["Request"]] = relationship("Request", back_populates="orders")
    # staff info
    status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus), default=OrderStatus.pending)
    delivery_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    manager_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    total_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    payment_method: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    paid: Mapped[bool] = mapped_column(Boolean, default=False)
    # user info
    delivery_address: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    client_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # misc
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    # relations
    ordered_items: Mapped[List["OrderItem"]] = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="order",
        cascade="all, delete-orphan",
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    # automated
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    order: Mapped[Optional["Order"]] = relationship("Order", back_populates="ordered_items")
    name: Mapped[str] = mapped_column(String)
    article_number: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    supplier_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    price: Mapped[float] = mapped_column(Float)
    quantity: Mapped[int] = mapped_column(Integer)
    selected: Mapped[bool] = mapped_column(Boolean, default=True)
    # user info
    client_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # staff info
    staff_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # unused
    availability: Mapped[Optional[str]] = mapped_column(String, nullable=True)


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        Index(
            "ix_conversations",
            "user_id",
            "request_id",
            "created_at",
            postgresql_using="btree",
            postgresql_ops={"created_at": "DESC"},
        ),
    )

    # automated
    id: Mapped[int] = mapped_column(primary_key=True)
    message_id: Mapped[int] = mapped_column(BigInteger, nullable=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    user: Mapped[Optional["User"]] = relationship("User", back_populates="messages")
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=True)
    order: Mapped[Optional["Order"]] = relationship("Order", back_populates="messages")
    request_id: Mapped[Optional[int]] = mapped_column(ForeignKey("requests.id", ondelete="CASCADE"), index=True, nullable=True)
    request: Mapped[Optional["Request"]] = relationship("Request", back_populates="messages")
    direction: Mapped[MessageDirection] = mapped_column(Enum(MessageDirection))
    type: Mapped[MessageType] = mapped_column(Enum(MessageType))
    status: Mapped[MessageStatus] = mapped_column(Enum(MessageStatus), default=MessageStatus.incoming)
    # info
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # misc
    is_seen: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    # relations
    files: Mapped[List["MessageFile"]] = relationship(
        "MessageFile",
        back_populates="message",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    catalog: Mapped[Optional["Offer"]] = relationship(
        "Offer",
        uselist=False,
        back_populates="message",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class MessageFile(Base):
    __tablename__ = "message_files"

    id: Mapped[int] = mapped_column(primary_key=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id", ondelete="CASCADE"), index=True)
    message: Mapped["Message"] = relationship("Message", back_populates="files")
    # info
    file_type: Mapped[FileType] = mapped_column(Enum(FileType), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    mime: Mapped[str] = mapped_column(String, nullable=False)
    # unused
    size: Mapped[int | None] = mapped_column(Integer)
    # path and url
    file_path: Mapped[str] = mapped_column(String, nullable=False)
    file_url: Mapped[str] = mapped_column(String, nullable=False)


class Offer(Base):
    __tablename__ = "offers"

    # auto
    id: Mapped[int] = mapped_column(primary_key=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id", ondelete="CASCADE"), unique=True)
    message: Mapped["Message"] = relationship("Message", back_populates="catalog")
    # misc
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    items: Mapped[List["OfferItem"]] = relationship(
        "OfferItem",
        back_populates="offer",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class OfferItem(Base):
    __tablename__ = "offer_items"

    # auto
    id: Mapped[int] = mapped_column(primary_key=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id", ondelete="CASCADE"), index=True)
    # details
    title: Mapped[str] = mapped_column(String, nullable=False)
    brand: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    stock: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    delivery: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    offer: Mapped["Offer"] = relationship("Offer", back_populates="items")


class Staff(Base):
    __tablename__ = "staff"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"),
                                         nullable=False, unique=True)
    user: Mapped["User"] = relationship("User", back_populates="staff", uselist=False)
    username: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String)
    role: Mapped[StaffRole] = mapped_column(Enum(StaffRole), default=StaffRole.manager)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_seen: Mapped[Optional[datetime]] = mapped_column(DateTime, default=datetime.utcnow)

    @property
    def password(self):
        raise AttributeError("Password is not stored on server!")

    @password.setter
    def password(self, pwd):
        self.hashed_password = bcrypt.hash(pwd)

    def verify_password(self, pwd):
        return bcrypt.verify(pwd, self.hashed_password)


class BotMeta(Base):
    __tablename__ = "bot_meta"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    bot_id: Mapped[Optional[int]] = mapped_column(BigInteger, unique=True, default=None, nullable=True)
    username: Mapped[Optional[str]] = mapped_column(String, default=None, nullable=True)
    first_name: Mapped[Optional[str]] = mapped_column(String, default=None, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class VINRequest(Base):
    __tablename__ = "vin_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    vin: Mapped[str] = mapped_column(String(17), index=True, unique=True, nullable=False)
    response: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
