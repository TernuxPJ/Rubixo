"""Offline testing kit for Rubixo BotClient handlers (zero token, zero network)."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional, Union

from .bot.enums import MessageSenderEnum, UpdateTypeEnum
from .bot.models import AuxData, Message, Update
from .health import health_snapshot
from .metrics import MetricsRegistry


@dataclass
class SentCall:
    method: str
    kwargs: Dict[str, Any]


class FakeBot:
    """In-memory mock replacement for BotClient to test handlers offline."""

    def __init__(self, bot_id: str = "b0_test_bot") -> None:
        self.bot_id = bot_id
        self.running = True
        self.handlers: Dict[str, List[Any]] = {}
        self.metrics = MetricsRegistry()
        self.calls: List[SentCall] = []
        self._ask_queue: Deque[Update] = deque()
        self._fake_files: Dict[str, bytes] = {}

    def queue_reply(self, update: Update) -> "FakeBot":
        """Queue a synthetic Update to be returned by the next ``await bot.ask(...)``."""
        self._ask_queue.append(update)
        return self

    def register_fake_file(self, file_id: str, payload: bytes) -> "FakeBot":
        """Register in-memory bytes returned by ``download_file(file_id, ...)``."""
        self._fake_files[file_id] = payload
        return self

    @property
    def last_call(self) -> Optional[SentCall]:
        return self.calls[-1] if self.calls else None

    def _record(self, method: str, **kwargs: Any) -> Dict[str, Any]:
        self.calls.append(SentCall(method=method, kwargs=kwargs))
        self.metrics.record_request(method, 1.0, ok=True)
        return {"message_id": f"msg_{len(self.calls)}", "status": "OK"}

    async def send_message(self, chat_id: str, text: str, **kwargs: Any) -> Dict[str, Any]:
        return self._record("send_message", chat_id=chat_id, text=text, **kwargs)

    async def edit_message_text(self, chat_id: str, message_id: str, text: str, **kwargs: Any) -> Dict[str, Any]:
        return self._record("edit_message_text", chat_id=chat_id, message_id=message_id, text=text, **kwargs)

    async def delete_message(self, chat_id: str, message_id: str) -> Dict[str, Any]:
        return self._record("delete_message", chat_id=chat_id, message_id=message_id)

    async def pin_chat_message(self, chat_id: str, message_id: str, disable_notification: bool = False) -> Dict[str, Any]:
        return self._record("pin_chat_message", chat_id=chat_id, message_id=message_id, disable_notification=disable_notification)

    async def ban_chat_member(self, chat_id: str, user_id: str) -> Dict[str, Any]:
        return self._record("ban_chat_member", chat_id=chat_id, user_id=user_id)

    async def unban_chat_member(self, chat_id: str, user_id: str) -> Dict[str, Any]:
        return self._record("unban_chat_member", chat_id=chat_id, user_id=user_id)

    async def send_poll(self, chat_id: str, question: str, options: List[str], **kwargs: Any) -> Dict[str, Any]:
        return self._record("send_poll", chat_id=chat_id, question=question, options=options, **kwargs)

    async def send_file(self, chat_id: str, file: Any, **kwargs: Any) -> Dict[str, Any]:
        return self._record("send_file", chat_id=chat_id, file=file, **kwargs)

    async def ask(
        self,
        chat_id: str,
        text: str,
        *,
        timeout: Optional[float] = 60.0,
        filter_func: Optional[Callable[[Any], bool]] = None,
    ) -> Update:
        self._record("ask", chat_id=chat_id, text=text, timeout=timeout)
        if not self._ask_queue:
            raise RuntimeError("FakeBot.ask() called with empty reply queue — call bot.queue_reply(...) first")
        return self._ask_queue.popleft()

    async def download_file(
        self,
        file_id: str,
        destination: Optional[Union[str, Path]] = None,
        *,
        save_as: Optional[Union[str, Path]] = None,
        resume: bool = True,
        as_bytes: bool = False,
        progress: Optional[Callable[[int, Optional[int]], Any]] = None,
        **kwargs: Any,
    ) -> Union[Path, bytes]:
        payload = self._fake_files.get(file_id, b"rubixo-fake-file-bytes")
        self._record("download_file", file_id=file_id, destination=str(destination or save_as or ""), resume=resume)
        if as_bytes:
            return payload
        dest = Path(destination if destination is not None else (save_as or f"{file_id}.bin"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(payload)
        if progress is not None:
            res = progress(len(payload), len(payload))
            if hasattr(res, "__await__"):
                await res
        return dest

    def health(self, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return health_snapshot(self, extra=extra)


def make_message(
    text: str,
    *,
    chat_id: str = "c0_test_chat",
    sender_id: str = "u0_test_user",
    message_id: str = "m_1",
    reply_to_message_id: Optional[str] = None,
    button_id: Optional[str] = None,
    bot: Optional[Any] = None,
    client: Optional[Any] = None,
) -> Update:
    """Create a synthetic Update(NewMessage) ready for offline handler testing."""
    aux = AuxData(button_id=button_id) if button_id else None
    msg = Message(
        message_id=message_id,
        text=text,
        time=1700000000,
        is_edited=False,
        sender_type=MessageSenderEnum.USER,
        sender_id=sender_id,
        reply_to_message_id=reply_to_message_id,
        aux_data=aux,
    )
    upd = Update(
        type=UpdateTypeEnum.NewMessage,
        chat_id=chat_id,
        new_message=msg,
    )
    bound = bot if bot is not None else client
    if bound is not None:
        upd._client = bound
    return upd


__all__ = ["FakeBot", "SentCall", "make_message"]
