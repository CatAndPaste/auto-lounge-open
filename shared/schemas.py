from datetime import datetime
from typing import Optional, Tuple, List
from pydantic import BaseModel, conint, Field, constr, validator
from pydantic import BaseModel, PositiveInt, conlist

# admin panel


class ConversationPreview(BaseModel):
    conv_key:   Tuple[int, Optional[int]]        # (user_id, request_id)
    user_id:    int
    user_name:  str
    request_id: Optional[int]
    request_status: Optional[str]
    last_message_id: int
    last_message_type: str
    last_message_time: datetime
    last_message_text: Optional[str]
    unseen: bool


# webapp

class OrderItemIn(BaseModel):
    item_id: PositiveInt
    quantity: PositiveInt


class OrderIn(BaseModel):
    offer_id: PositiveInt
    items: conlist(OrderItemIn, min_length=1)


# api


# ...
