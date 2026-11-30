"""Offline testing kit for Rubixo BotClient handlers (zero token, zero network)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .bot.enums import MessageSenderEnum, UpdateTypeEnum
from .bot.models import Message, Update


@dataclass
class SentCall:
    method: str
    kwargs: Dict[str, Any]


class FakeBot:
    """In-memory mock replacement for BotClient to test handlers offline."""

    def __init__(self, bot_id: str = "b0_test_bot") -> None:
        self.bot_id = bot_id
        self.calls: List[SentCall] = []

    def _record(self, method: str, **kwargs: Any) -> Dict[str, Any]:
        self.calls.append(SentCall(method=method, kwargs=kwargs))
        return {"message_id": f"msg_{len(self.calls)}", "status": "OK"}

    async def send_message(self, chat_id: str, text: str, **kwargs: Any) -> Dict[str, Any]:
        return self._record("send_message", chat_id=chat_id, text=text, **kwargs)

    async def edit_message_text(self, chat_id: str, message_id: str, text: str, **kwargs: Any) -> Dict[str, Any]:
        return self._record("edit_message_text", chat_id=chat_id, message_id=message_id, text=text, **kwargs)

    async def delete_message(self, chat_id: str, message_id: str) -> Dict[str, Any]:
        return self._record("delete_message", chat_id=chat_id, message_id=message_id)

    async def send_poll(self, chat_id: str, question: str, options: List[str], **kwargs: Any) -> Dict[str, Any]:
        return self._record("send_poll", chat_id=chat_id, question=question, options=options, **kwargs)

    async def ban_chat_member(self, chat_id: str, user_id: str) -> Dict[str, Any]:
        return self._record("ban_chat_member", chat_id=chat_id, user_id=user_id)

    async def pin_chat_message(self, chat_id: str, message_id: str, **kwargs: Any) -> Dict[str, Any]:
        return self._record("pin_chat_message", chat_id=chat_id, message_id=message_id, **kwargs)


def make_message(
    text: str = "hello",
    *,
    chat_id: str = "u0_test_chat",
    sender_id: str = "u0_test_user",
    message_id: str = "1001",
    bot: Optional[Any] = None,
) -> Update:
    """Construct a realistic Rubixo Bot Update object for offline handler unit tests."""
    msg = Message(
        message_id=message_id,
        text=text,
        time="1700000000",
        is_edited=False,
        sender_type=MessageSenderEnum.USER,
        sender_id=sender_id,
    )
    upd = Update(
        type=UpdateTypeEnum.NewMessage,
        chat_id=chat_id,
        new_message=msg,
    )
    if bot is not None:
        upd.client = bot
    return upd


__all__ = ["FakeBot", "SentCall", "make_message"]
