from aiogram import types, Bot
from aiogram.exceptions import TelegramBadRequest

# basic (safe methods: -> 429 handler -> 4096 symbols handler -> bad markup handler)
async def send_message():
    """
    Sends Message with provided content, if no reply_markup puts ClearReplyKeyboardMarkup in it.
    """


# reply_keyboard
async def force_remove_reply_keyboard():
    """
    Creates empty message with ClearReplyKeyboardMarkup, then removes it. When no other options left.
    """

# useful methods
async def edit_or_ignore():
    """Attempts to edit message, if no message found, does nothing"""
    pass


async def delete_or_ignore():
    pass


async def edit_or_new(bot: Bot, message: types.Message = None, message_id: int = None): #, content: TelegramMessage, new_content: TelegramMessage | None):
    """
    Recieves message or message_id, attempts to edit it, if fails, sends new message
    If 2 message contents provided, first one will be used to try and edit the message, in case if it's removed, second
    will be sent as new. If 1 content provided, it will be used to edit and to send new message
    Returns new_message (types.Message), is_edited (bool)
    """
    """if message is None and message_id is None:
        raise ValueError("Both message and message_id args are None, can't find target message!")
    try:
        await message.edit_text(**content)
    except TelegramBadRequest as e:
        if "not modified" in str(e):
            return
        await message.answer(**content)"""


async def reply_or_new(bot: Bot,  message: types.Message = None, message_id: int = None): #, reply_content: TelegramMessage, new_content: TelegramMessage | None):
    """
    Need to make pydantic schema for TelegramMessage or use one if provided with aiogram
    If 2 message contents provided, first one will be used to try and reply to the original message, in case if it's
    removed, second will be sent as new. If 1 content provided, it will be used to edit and to send new message
    Returns new_message, is_replied (bool)
    """

# Old
# Currently used
async def safe_edit(msg: types.Message, text: str, **kw):
    try:
        await msg.edit_text(text, **kw)
    except TelegramBadRequest as e:
        if "not modified" in str(e):
            return
        await msg.answer(text, **kw)
