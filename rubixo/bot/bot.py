from enum import Enum
"""Client utilities for interacting with the Rubika bot API."""

import asyncio
import dataclasses
import hashlib
import hmac
import inspect
import mimetypes
from pathlib import Path
import aiohttp
from aiohttp import web
from aiohttp.client_exceptions import (
    ClientError,
    ClientResponseError,
)
import json
from typing import Any, Callable, Dict, List, Literal, Optional, Sequence, Union, Tuple, Type
import logging
from collections import deque
import time
import uuid

from rubixo.parser.markdown import Markdown
from rubixo.bot.enums import ChatKeypadTypeEnum, UpdateTypeEnum
from rubixo.bot.filters import Filter
from rubixo.bot.models import (
    Keypad,
    InlineMessage,
    Metadata,
    Update,
    Message,
    MessageId,
    Chat,
    Bot,
)
from rubixo.bot.exceptions import APIException
from rubixo.enums import ParseMode
from rubixo.plugins import PluginManager, Plugin

# Setup logging
# logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger(__name__)

from ..metrics import MetricsRegistry
from ..health import health_snapshot
from .router import Router


class BotClient:
    """
    Asynchronous client for managing Rubika bot interactions.

    Attributes:
        token: Bot authentication token provided by Rubika.
        base_url: The base URL for API requests.
        handlers: A dictionary of registered handlers.
        start_handlers: A list of registered startup handlers.
        shutdown_handlers: A list of registered shutdown handlers.
        middlewares: A list of registered middleware functions.
        session: The active aiohttp session.
        running: A flag indicating whether the client is running.
        next_offset_id: The next offset ID for API requests.
        processed_messages: A deque of processed messages.
        rate_limit: The minimum delay in seconds between API requests.
        last_request_time: The last time an API request was made.
        first_get_updates: A flag indicating whether this is the first get updates request.
        use_webhook: A flag indicating whether the client should operate in webhook mode.
        timeout: The overall timeout for API requests.
        connector: An optional shared aiohttp connector instance.
        max_retries: The maximum number of retries for retryable responses.
        backoff_factor: The base delay in seconds for exponential backoff.
        retry_statuses: A set of HTTP status codes that should trigger retries.
    """

    BASE_URL = "https://botapi.rubika.ir/v3/{}/"

    @staticmethod
    def _format_base_url(template: str, token: str) -> str:
        try:
            url = template.format(token)
        except (IndexError, KeyError):
            url = template
        if not url.endswith("/"):
            url = f"{url}/"
        return url

    def __init__(
        self,
        token: str,
        rate_limit: float = 0.5,
        use_webhook: bool = False,
        timeout: Union[int, float] = 10.0,
        poll_interval: Union[int, float] = 0.5,
        connector: "aiohttp.TCPConnector" = None,
        max_retries: int = 3,
        backoff_factor: float = 0.5,
        retry_statuses: Optional[Tuple[int, ...]] = None,
        long_poll_timeout: float = 10.0,
        parse_mode: Optional[Union[ParseMode, str]] = ParseMode.MARKDOWN,
        persist_offset: bool = True,
        plugins: Optional[Sequence[str]] = None,
        auto_enable_plugins: bool = False,
        plugin_entry_point_group: str = "rubixo.plugins",
        plugin_manager_class: Type[PluginManager] = PluginManager,
        auto_discover_plugins: bool = True,
        plugin_configs: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> None:
        """
        Initialize a new :class:`BotClient` instance.

        Args:
            token: Bot authentication token provided by Rubika.
            rate_limit: Minimum delay in seconds between API requests.
            use_webhook: Whether the client should operate in webhook mode.
            timeout: Overall timeout for API requests.
            poll_interval: Delay between successive long-polling iterations.
            connector: Optional shared aiohttp connector instance.
            max_retries: Maximum number of retries for retryable responses.
            backoff_factor: Base delay (in seconds) for exponential backoff.
            retry_statuses: HTTP status codes that should trigger retries.
            persist_offset: Persist "next_offset_id" to disk during long polling when True.
        """

        self.token = token
        self.persist_offset = bool(persist_offset)
        self._offset_file: Optional[Path] = None
        self.base_url = self._format_base_url(self.BASE_URL, token)
        self.handlers: Dict[str, List[Tuple[Tuple[Filter, ...], Callable]]] = {}
        self.start_handlers: List[Callable] = []
        self.shutdown_handlers: List[Callable] = []
        self.middlewares: List[Callable] = []
        self.error_handlers: List[Callable] = []
        self._waiters: Dict[str, List[Tuple[Optional[Callable], asyncio.Future]]] = {}
        self.metrics = MetricsRegistry()
        self._webhook_secret: Optional[str] = None
        self.session = None
        self.running = False
        self.next_offset_id = (
            self._load_persisted_offset() if self.persist_offset else None
        )
        self.processed_messages = deque(maxlen=1000)
        self.recent_long_poll_updates: List[str] = []
        self._markdown = Markdown()
        self.rate_limit = rate_limit
        self.last_request_time = 0
        self.first_get_updates = True
        self.use_webhook = use_webhook
        self.timeout = timeout
        self.poll_interval = float(poll_interval)
        self.connector = connector
        self.max_retries = max(1, int(max_retries))
        self.backoff_factor = max(0.0, float(backoff_factor))
        self.retry_statuses = set(retry_statuses or (408, 425, 429, 500, 502, 503, 504))
        self._session_lock = asyncio.Lock()
        self.long_poll_timeout = float(long_poll_timeout)
        self._default_plugins = list(plugins or [])
        self.auto_enable_plugins = bool(auto_enable_plugins)
        self.plugin_manager = plugin_manager_class(
            self,
            entry_point_group=plugin_entry_point_group,
            auto_discover=auto_discover_plugins,
            plugin_configs=plugin_configs,
        )
        logger.info(
            "Rubika client initialized (use_webhook=%s, rate_limit=%.2fs)",
            use_webhook,
            rate_limit,
        )
        self.parse_mode = self._normalize_parse_mode(parse_mode)

    @staticmethod
    def _normalize_parse_mode(
        parse_mode: Optional[Union[ParseMode, str]]
    ) -> Optional[ParseMode]:
        if parse_mode is None:
            return None
        if isinstance(parse_mode, ParseMode):
            return parse_mode
        if isinstance(parse_mode, str):
            value = parse_mode.strip()
            if not value:
                return None
            try:
                return ParseMode(value.lower())
            except ValueError as exc:  # pragma: no cover - defensive
                allowed = ", ".join(mode.value for mode in ParseMode)
                raise ValueError(
                    f"Unsupported parse_mode {parse_mode!r}. Expected one of: {allowed}"
                ) from exc
        raise TypeError(
            "parse_mode must be an instance of ParseMode, a string, or None"
        )

    def _resolve_parse_mode(
        self, parse_mode: Optional[Union[ParseMode, str]]
    ) -> Optional[ParseMode]:
        return (
            self._normalize_parse_mode(parse_mode)
            if parse_mode is not None
            else self.parse_mode
        )

    def _apply_text_formatting(
        self,
        payload: Dict[str, Any],
        text: Optional[str],
        parse_mode: Optional[Union[ParseMode, str]],
        metadata: Optional[Metadata] = None,
    ) -> Optional[ParseMode]:
        """
        Apply text formatting (parse_mode) and metadata to the payload.
        
        Args:
            payload: The request payload dictionary to update.
            text: The text content to format.
            parse_mode: The parse mode to use (Markdown, HTML, or None).
            metadata: Optional metadata to include in the payload.
            
        Returns:
            The resolved parse mode that was applied.
        """
        resolved_parse_mode = self._resolve_parse_mode(parse_mode)
        
        # Apply parse mode formatting
        if isinstance(text, str):
            if resolved_parse_mode is ParseMode.MARKDOWN:
                payload.update(self._markdown.to_metadata(text))
            elif resolved_parse_mode is ParseMode.HTML:
                markdown_text = self._markdown.to_markdown(text)
                payload.update(self._markdown.to_metadata(markdown_text))
        
        # Apply metadata if provided
        if isinstance(metadata, Metadata):
            payload["metadata"] = dataclasses.asdict(metadata)
            
        return resolved_parse_mode
    
    def _apply_text_parse_mode(
        self,
        payload: Dict[str, Any],
        text: Optional[str],
        parse_mode: Optional[Union[ParseMode, str]],
    ) -> Optional[ParseMode]:
        """Deprecated: Use _apply_text_formatting instead."""
        return self._apply_text_formatting(payload, text, parse_mode, None)

    def on_start(self):
        """
        Decorator to register startup handlers.

        Example:
            @bot.on_start()
            async def hello(bot):
                print("Bot started!")
        """
        def decorator(func: Callable):
            self.start_handlers.append(func)
            return func
        return decorator

    async def __aenter__(self) -> "BotClient":
        """Asynchronous context manager entry point."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        """Ensure the client stops when leaving an async context."""
        await self.stop()

    def __enter__(self) -> "BotClient":
        """Synchronous context manager entry point."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        """Ensure the client stops when leaving a sync context."""
        self.stop()

    async def _rate_limit_delay(self):
        """
        Enforce the rate limit by waiting for a certain amount of time.

        This method checks the time elapsed since the last request and waits
        for the remaining time if necessary.
        """
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit:
            await asyncio.sleep(self.rate_limit - elapsed)
        self.last_request_time = time.time()

    async def start(self):
        """Start the client session and execute registered startup hooks."""
        await self._ensure_session()
        self.running = True

        if self.auto_enable_plugins:
            await self.enable_plugins()

        for handler in self.start_handlers:
            if inspect.iscoroutinefunction(handler):
                await handler(self)
            else:
                handler(self)

        logger.info("Rubixo bot client started")

    async def stop(self):
        """Stop the client and run shutdown hooks."""
        await self.plugin_manager.disable_all()
        await self._close_session()
        self.running = False

        for handler in self.shutdown_handlers:
            if inspect.iscoroutinefunction(handler):
                await handler(self)
            else:
                handler(self)

        logger.info("Rubixo bot client stopped")
    
    def on_shutdown(self):
        """
        Decorator to register shutdown handlers.
        
        Example:
            @bot.on_shutdown()
            async def bye(bot):
                print("Bot stopped!")
        """
        def decorator(func: Callable):
            self.shutdown_handlers.append(func)
            return func
        return decorator
    
    def middleware(self):
        """
        Decorator to register a middleware function.

        Middleware receives (bot, update, next_middleware).
        It must call `await next_middleware()` to continue chain.

        Example:
            @bot.middleware()
            async def logger(bot, update, call_next):
                print("🔹 Update received:", update)
                await call_next()
        """
        def decorator(func: Callable):
            self.middlewares.append(func)
            logger.info("Middleware %s registered", func.__name__)
            return func
        return decorator

    async def enable_plugins(self, identifiers: Optional[Sequence[str]] = None) -> List[Plugin]:
        """Enable the given plugins or the configured defaults."""
        plugins_to_enable: Sequence[str]
        if identifiers is not None:
            plugins_to_enable = identifiers
        elif self._default_plugins:
            plugins_to_enable = self._default_plugins
        else:
            plugins_to_enable = self.plugin_manager.registered_plugins

        if not plugins_to_enable:
            return []

        return await self.plugin_manager.enable_many(plugins_to_enable)

    async def disable_plugins(self, identifiers: Optional[Sequence[str]] = None) -> None:
        """Disable provided plugins or all enabled plugins when omitted."""
        if identifiers is None:
            await self.plugin_manager.disable_all()
            return

        for identifier in identifiers:
            await self.plugin_manager.disable(identifier)

    def register_plugin(self, plugin_cls: Type[Plugin], *, name: Optional[str] = None) -> str:
        """Register a plugin class with the internal manager."""
        return self.plugin_manager.register_plugin(plugin_cls, name=name)

    async def _make_request(
        self, method: str, data: Dict, *, extra_timeout: Optional[float] = None
    ) -> Dict:
        """Perform an API request with retry and response validation."""
        await self._rate_limit_delay()
        timeout = None
        if extra_timeout is not None:
            total_timeout = self.timeout + max(0.0, float(extra_timeout))
            timeout = aiohttp.ClientTimeout(total=total_timeout)

        last_error: Optional[BaseException] = None
        url = f"{self.base_url}{method}"

        for attempt in range(1, self.max_retries + 1):
            try:
                await self._ensure_session()
                if not self.session:
                    raise RuntimeError("Client session is not initialized")

                async with self.session.post(url, json=data, timeout=timeout) as response:
                    raw_body = await response.text()

                    if response.status >= 400:
                        cleaned_msg = self._summarize_error_body(
                            raw_body, response.reason, response.status
                        )
                        error = APIException(
                            status=str(response.status),
                            dev_message=cleaned_msg,
                        )
                        raise error

                    try:
                        result = json.loads(raw_body) if raw_body else {}
                    except json.JSONDecodeError as exc:
                        raise APIException(
                            status="InvalidResponse",
                            dev_message=raw_body or str(exc),
                        ) from exc

                    if not isinstance(result, dict):
                        raise APIException(
                            status="InvalidResponse",
                            dev_message=f"Unexpected response type: {type(result).__name__}",
                        )

                    logger.debug(
                        "API response for %s returned status=%s",
                        method,
                        result.get("status"),
                    )

                    if result.get("status") != "OK":
                        raise APIException(
                            status=result.get("status", "ERROR"),
                            dev_message=result.get("dev_message"),
                        )

                    if "data" not in result:
                        raise APIException(
                            status="InvalidResponse",
                            dev_message=f"Missing data field in response for {method}",
                        )

                    return result["data"]

            except APIException as exc:
                last_error = exc
                if (
                    attempt < self.max_retries
                    and exc.status is not None
                    and str(exc.status).isdigit()
                    and self._is_retryable_status(int(str(exc.status)))
                ):
                    log_fn = logger.debug if method == "getUpdates" else logger.warning
                    log_fn(
                        "Retryable API error on %s attempt %s: %s",
                        method,
                        attempt,
                        exc.dev_message or exc.status,
                    )
                    await self._sleep_backoff(attempt)
                    continue
                raise
            except (ClientError, asyncio.TimeoutError) as exc:
                last_error = exc
                await self._close_session()
                if attempt < self.max_retries:
                    logger.warning(
                        "Network error on %s attempt %s: %s",
                        method,
                        attempt,
                        str(exc),
                    )
                    await self._sleep_backoff(attempt)
                    continue
                break

        if last_error:
            raise last_error

        raise APIException(status="UnknownError", dev_message=f"Failed to call {method}")

    async def _ensure_session(self) -> None:
        """Ensure there is an open aiohttp session available for use."""
        if self.session and not self.session.closed:
            return

        async with self._session_lock:
            if self.session and not self.session.closed:
                return

            timeout = aiohttp.ClientTimeout(total=self.timeout)
            connector = self.connector or aiohttp.TCPConnector(
                limit=50,
                limit_per_host=10,
                ttl_dns_cache=300,
                enable_cleanup_closed=True,
            )
            connector_owner = self.connector is None
            self.session = aiohttp.ClientSession(
                timeout=timeout,
                connector=connector,
                connector_owner=connector_owner,
                headers={"user-agent": "rubixo-7.1.32"}
            )

    async def _close_session(self) -> None:
        """Close the active aiohttp session if it exists."""
        if self.session and not self.session.closed:
            await self.session.close()
        self.session = None

    def _offset_storage_path(self) -> Optional[Path]:
        """Build and memoize the file path for persisting offset IDs."""
        if not self.persist_offset:
            return None
        if self._offset_file is None:
            token_hash = hashlib.sha256(self.token.encode("utf-8")).hexdigest()[:16]
            self._offset_file = Path.cwd() / f".rubixo_offset_{token_hash}"
        return self._offset_file

    def _load_persisted_offset(self) -> Optional[str]:
        """Load the last persisted offset ID from disk, if available."""
        path = self._offset_storage_path()
        if not path or not path.is_file():
            return None
        try:
            value = path.read_text(encoding="utf-8").strip()
            return value or None
        except OSError as exc:  # pragma: no cover - defensive
            logger.warning("Failed to read offset from %s: %s", path, exc)
            return None

    def _persist_offset_id(self, offset_id: Optional[str]) -> None:
        """Persist or clear the stored offset ID based on the provided value."""
        path = self._offset_storage_path()
        if not path:
            return
        if not offset_id:
            try:
                path.unlink()
            except FileNotFoundError:
                return
            except OSError as exc:  # pragma: no cover - defensive
                logger.warning("Failed to remove offset file %s: %s", path, exc)
            return
        try:
            path.write_text(str(offset_id), encoding="utf-8")
        except OSError as exc:  # pragma: no cover - defensive
            logger.warning("Failed to persist offset to %s: %s", path, exc)

    @staticmethod
    def _summarize_error_body(raw_body: str, reason: Optional[str], status: int) -> str:
        text = (raw_body or "").strip()
        if not text:
            return f"HTTP {status} {reason or 'Error'}"
        low = text.lower()
        if "<html" in low or "<!doctype html" in low or "<body" in low:
            return f"HTTP {status} {reason or 'Bad Gateway'} (transient upstream gateway error)"
        if len(text) > 220:
            return text[:220] + "..."
        return text

    def _is_retryable_status(self, status: Optional[int]) -> bool:
        return status in self.retry_statuses if status is not None else False

    async def _sleep_backoff(self, attempt: int) -> None:
        """Wait for an exponentially increasing delay between retries."""
        if self.backoff_factor <= 0:
            return
        delay = self.backoff_factor * (2 ** (attempt - 1))
        await asyncio.sleep(delay)

    async def get_me(self) -> Bot:
        result = await self._make_request("getMe", {})
        return Bot(**result["bot"])

    @staticmethod
    def _strip_none(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: BotClient._strip_none(v) for k, v in obj.items() if v is not None}
        if isinstance(obj, list):
            return [BotClient._strip_none(v) for v in obj if v is not None]
        if isinstance(obj, Enum):
            return obj.value
        return obj

    @staticmethod
    def _serialize_keypad(keypad: Any) -> Optional[Dict[str, Any]]:
        if keypad is None:
            return None
        if hasattr(keypad, "build") and callable(keypad.build):
            keypad = keypad.build()
        if dataclasses.is_dataclass(keypad):
            raw = dataclasses.asdict(keypad)
        elif isinstance(keypad, dict):
            raw = keypad
        else:
            raw = dict(keypad)
        return BotClient._strip_none(raw)

    @staticmethod
    def _apply_keypads(
        payload: Dict[str, Any],
        chat_keypad: Any = None,
        inline_keypad: Any = None,
        chat_keypad_type: Any = None,
    ) -> None:
        kp_type = (chat_keypad_type.value if hasattr(chat_keypad_type, "value") else chat_keypad_type) if hasattr(chat_keypad_type, "value") else (chat_keypad_type or "None")
        if chat_keypad is not None:
            if kp_type in ("None", None, ""):
                kp_type = ChatKeypadTypeEnum.NEW.value
            if kp_type != ChatKeypadTypeEnum.REMOVE.value:
                payload["chat_keypad"] = BotClient._serialize_keypad(chat_keypad)
        payload["chat_keypad_type"] = kp_type
        if inline_keypad is not None:
            payload["inline_keypad"] = BotClient._serialize_keypad(inline_keypad)

    async def send_message(
        self,
        chat_id: str,
        text: str,
        chat_keypad: Optional[Keypad] = None,
        inline_keypad: Optional[Keypad] = None,
        disable_notification: bool = False,
        reply_to_message_id: Optional[str] = None,
        chat_keypad_type: ChatKeypadTypeEnum = ChatKeypadTypeEnum.NONE,
        parse_mode: Optional[Union[ParseMode, str]] = None,
        metadata: Optional[Metadata] = None,
    ) -> MessageId:
        payload = {
            "chat_id": chat_id,
            "text": text,
            "disable_notification": disable_notification,
        }

        self._apply_keypads(payload, chat_keypad=chat_keypad, inline_keypad=inline_keypad, chat_keypad_type=chat_keypad_type)
        if reply_to_message_id:
            payload["reply_to_message_id"] = str(reply_to_message_id)
        if text:
            self._apply_text_formatting(payload, text, parse_mode, metadata)

        result = await self._make_request("sendMessage", payload)
        result["chat_id"] = chat_id
        result["client"] = self
        return MessageId(**result)

    async def send_sticker(
        self,
        chat_id: str,
        sticker_id: str,
        chat_keypad: Optional[Keypad] = None,
        inline_keypad: Optional[Keypad] = None,
        disable_notification: bool = False,
        reply_to_message_id: Optional[str] = None,
        chat_keypad_type: ChatKeypadTypeEnum = ChatKeypadTypeEnum.NONE,
    ) -> MessageId:
        payload = {
            "chat_id": chat_id,
            "sticker_id": sticker_id,
            "disable_notification": disable_notification,
        }
        self._apply_keypads(payload, chat_keypad=chat_keypad, inline_keypad=inline_keypad, chat_keypad_type=chat_keypad_type)
        if reply_to_message_id:
            payload["reply_to_message_id"] = str(reply_to_message_id)

        result = await self._make_request("sendSticker", payload)
        result["chat_id"] = chat_id
        result["client"] = self
        return MessageId(**result)

    async def send_file(
        self,
        chat_id: str,
        file: Optional[Union[str, Path]] = None,
        file_id: Optional[str] = None,
        text: Optional[str] = None,
        file_name: Optional[str] = None,
        type: Literal["File", "Image", "Voice", "Music", "Gif", "Video"] = "File",
        chat_keypad: Optional[Keypad] = None,
        inline_keypad: Optional[Keypad] = None,
        disable_notification: bool = False,
        reply_to_message_id: Optional[str] = None,
        chat_keypad_type: ChatKeypadTypeEnum = ChatKeypadTypeEnum.NONE,
        parse_mode: Optional[Union[ParseMode, str]] = None,
        metadata: Optional[Metadata] = None,
    ) -> MessageId:
        if file:
            file_name = file_name or Path(file).name
            upload_url = await self.request_send_file(type)
            file_id = await self.upload_file(upload_url, file_name, file)

        payload = {
            "chat_id": chat_id,
            "file_id": file_id,
            "text": text,
            "disable_notification": disable_notification,
        }
        self._apply_keypads(payload, chat_keypad=chat_keypad, inline_keypad=inline_keypad, chat_keypad_type=chat_keypad_type)
        if reply_to_message_id:
            payload["reply_to_message_id"] = str(reply_to_message_id)
        self._apply_text_formatting(payload, text, parse_mode, metadata)
        
        result = await self._make_request("sendFile", payload)
        result["chat_id"] = chat_id
        result["client"] = self
        result["file_id"] = file_id
        return MessageId(**result)
    
    async def send_music(
        self,
        chat_id: str,
        file: Optional[Union[str, Path]] = None,
        file_id: Optional[str] = None,
        text: Optional[str] = None,
        file_name: Optional[str] = None,
        chat_keypad: Optional[Keypad] = None,
        inline_keypad: Optional[Keypad] = None,
        disable_notification: bool = False,
        reply_to_message_id: Optional[str] = None,
        chat_keypad_type: ChatKeypadTypeEnum = ChatKeypadTypeEnum.NONE,
        parse_mode: Optional[Union[ParseMode, str]] = None,
        metadata: Optional[Metadata] = None,
    ) -> MessageId:
        if file:
            file_name = file_name or Path(file).name
            upload_url = await self.request_send_file("File")
            file_id = await self.upload_file(upload_url, file_name[:-4] + ".ogg", file)

        payload = {
            "chat_id": chat_id,
            "file_id": file_id,
            "text": text,
            "disable_notification": disable_notification,
        }
        self._apply_keypads(payload, chat_keypad=chat_keypad, inline_keypad=inline_keypad, chat_keypad_type=chat_keypad_type)
        if reply_to_message_id:
            payload["reply_to_message_id"] = str(reply_to_message_id)
        if text:
            self._apply_text_formatting(payload, text, parse_mode, metadata)

        result = await self._make_request("sendFile", payload)
        result["chat_id"] = chat_id
        result["client"] = self
        result["file_id"] = file_id
        return MessageId(**result)

    async def send_voice(
        self,
        chat_id: str,
        file: Optional[Union[str, Path]] = None,
        file_id: Optional[str] = None,
        text: Optional[str] = None,
        file_name: Optional[str] = None,
        chat_keypad: Optional[Keypad] = None,
        inline_keypad: Optional[Keypad] = None,
        disable_notification: bool = False,
        reply_to_message_id: Optional[str] = None,
        chat_keypad_type: ChatKeypadTypeEnum = ChatKeypadTypeEnum.NONE,
        parse_mode: Optional[Union[ParseMode, str]] = None,
        metadata: Optional[Metadata] = None,
    ) -> MessageId:
        if file:
            file_name = file_name or Path(file).name
            upload_url = await self.request_send_file("File")
            file_id = await self.upload_file(upload_url, file_name[:-4] + ".ogg", file)

        payload = {
            "chat_id": chat_id,
            "file_id": file_id,
            "text": text,
            "disable_notification": disable_notification,
        }
        self._apply_keypads(payload, chat_keypad=chat_keypad, inline_keypad=inline_keypad, chat_keypad_type=chat_keypad_type)
        if reply_to_message_id:
            payload["reply_to_message_id"] = str(reply_to_message_id)
        if text:
            self._apply_text_formatting(payload, text, parse_mode, metadata)

        result = await self._make_request("sendFile", payload)
        result["chat_id"] = chat_id
        result["client"] = self
        result["file_id"] = file_id
        return MessageId(**result)

    async def request_send_file(
        self, type: Literal["File", "Image", "Voice", "Music", "Gif", "Video"]
    ) -> str:
        if type not in ["File", "Image", "Voice", "Music", "Gif", "Video"]:
            raise ValueError(
                "type is just be in ['File', 'Image', 'Voice', 'Music', 'Gif', 'Video']"
            )

        result = await self._make_request("requestSendFile", {"type": type})
        return result["upload_url"]

    async def upload_file(self, url: str, file_name: str, file_path: str) -> str:
        form = aiohttp.FormData()
        form.add_field(
            name="file",
            value=open(file_path, "rb"),
            filename=file_name,
            content_type="application/octet-stream",  # Replace if the real MIME type is known.
        )

        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=form, ssl=False) as res:
                if res.status != 200:
                    text = await res.text()
                    raise aiohttp.ClientResponseError(
                        res.request_info, res.history, status=res.status, message=text
                    )

                data = await res.json()
                return data["data"]["file_id"]  # Ensure this matches the upstream JSON shape.

    async def get_file(self, file_id: str) -> str:
        result = await self._make_request("getFile", {"file_id": file_id})
        return result["download_url"]

    async def send_poll(
        self,
        chat_id: str,
        question: str,
        options: List[str],
        type: Literal["Regular", "Quiz"] = "Regular",
        allows_multiple_answers: bool = False,
        is_anonymous: bool = True,
        correct_option_index: Optional[int] = None,
        explanation: Optional[str] = None,
        reply_to_message_id: Optional[str] = None,
        disable_notification: bool = False,
        chat_keypad: Optional[Keypad] = None,
        chat_keypad_type: ChatKeypadTypeEnum = ChatKeypadTypeEnum.NONE,

    ) -> MessageId:
        result = await self._make_request(
            "sendPoll", {
                "chat_id": chat_id,
                "question": question,
                "options": options,
                "type": type,
                "allows_multiple_answers": allows_multiple_answers,
                "is_anonymous": is_anonymous,
                "correct_option_index": correct_option_index,
                "explanation": explanation,
                "reply_to_message_id": reply_to_message_id,
                "disable_notification": disable_notification,
                "chat_keypad": dataclasses.asdict(chat_keypad),
            }
        )
        result["chat_id"] = chat_id
        result["client"] = self
        return MessageId(**result)

    async def send_location(
        self,
        chat_id: str,
        latitude: Union[str, float],
        longitude: Union[str, float],
        chat_keypad: Optional[Keypad] = None,
        disable_notification: bool = False,
        reply_to_message_id: Optional[str] = None,
        chat_keypad_type: ChatKeypadTypeEnum = ChatKeypadTypeEnum.NONE,
    ) -> MessageId:
        payload = {
            "chat_id": chat_id,
            "latitude": str(latitude),
            "longitude": str(longitude),
            "disable_notification": disable_notification,
        }
        if chat_keypad:
            self._apply_keypads(payload, chat_keypad=chat_keypad, chat_keypad_type=chat_keypad_type)
        if reply_to_message_id:
            payload["reply_to_message_id"] = str(reply_to_message_id)
        result = await self._make_request("sendLocation", payload)
        result["chat_id"] = chat_id
        result["client"] = self
        return MessageId(**result)

    async def send_contact(
        self,
        chat_id: str,
        first_name: str,
        last_name: str,
        phone_number: str,
        chat_keypad: Optional[Keypad] = None,
        disable_notification: bool = False,
        reply_to_message_id: Optional[str] = None,
        chat_keypad_type: ChatKeypadTypeEnum = ChatKeypadTypeEnum.NONE,
    ) -> MessageId:
        payload = {
            "chat_id": chat_id,
            "first_name": first_name,
            "last_name": last_name,
            "phone_number": phone_number,
            "disable_notification": disable_notification,
        }

        if chat_keypad:
            self._apply_keypads(payload, chat_keypad=chat_keypad, chat_keypad_type=chat_keypad_type)
        if reply_to_message_id:
            payload["reply_to_message_id"] = str(reply_to_message_id)

        result = await self._make_request("sendContact", payload)
        result["chat_id"] = chat_id
        result["client"] = self
        return MessageId(**result)

    async def get_updates(
        self, limit: int = 100, offset_id: str = ""
    ) -> List[Update]:
        """
        Fetch updates from the server.

        Args:
            limit (int): Maximum number of updates to fetch.
            offset_id (str): Offset for pagination.

        Returns:
            List[Update]: Parsed updates as Update objects.
        """
        # Build payload inline to avoid redundant conditionals.
        data = {"limit": limit, **({"offset_id": offset_id} if offset_id else {})}

        response = await self._make_request("getUpdates", data)
        updates_raw = response.get("updates")
        if not updates_raw:
            return []

        # Use list comprehension to parse updates efficiently.
        return [
            Update(
                type=u.get("type", ""),
                chat_id=u.get("chat_id", ""),
                client=self,
                removed_message_id=str(u.get("removed_message_id", "")),
            )
            for u in updates_raw
        ]

    async def updater(
        self,
        limit: int = 100,
        offset_id: str = "",
        poll_timeout: Optional[float] = None,
    ) -> List[Union[Update, InlineMessage]]:
        data = {"limit": limit}
        updates: List[Union[Update, InlineMessage]] = []

        offset_value = offset_id or self.next_offset_id
        if offset_value:
            data["offset_id"] = offset_value

        if poll_timeout:
            data["timeout"] = max(1, int(poll_timeout))

        try:
            response = await self._make_request(
                "getUpdates", data, extra_timeout=poll_timeout if poll_timeout else None
            )

            new_offset_id = response.get("next_offset_id", self.next_offset_id)
            if new_offset_id != self.next_offset_id:
                self.next_offset_id = new_offset_id
                self._persist_offset_id(new_offset_id)

            response_updates = response.get("updates") or ()
            if response_updates:
                for item in response_updates:
                    update_type = item.get("type")
                    if update_type == UpdateTypeEnum.RemovedMessage:
                        continue

                    dedup_key = self._build_raw_update_key(item)
                    if dedup_key and dedup_key in self.recent_long_poll_updates:
                        logger.debug("Skipping duplicate long-poll update: %s", dedup_key)
                        continue

                    update = self._parse_update(item)
                    if update:
                        if dedup_key:
                            self._remember_long_poll_update(dedup_key)
                        updates.append(update)

        except APIException as e:
            if e.status is not None and str(e.status).isdigit() and self._is_retryable_status(int(str(e.status))):
                logger.debug("Transient getUpdates gateway error (%s): %s", e.status, e.dev_message)
            else:
                logger.warning("getUpdates API error (%s): %s", e.status, e.dev_message)
        except Exception as e:
            logger.debug("Transient getUpdates network error: %s", e)

        if self.first_get_updates:
            self.first_get_updates = False
            return []

        return updates

    def _build_raw_update_key(self, item: Dict[str, Any]) -> Optional[str]:
        update_type = item.get("type")
        if not update_type:
            return None
        if update_type == UpdateTypeEnum.RemovedMessage:
            message_id = item.get("removed_message_id")
            if not message_id:
                return None
            return f"{update_type}:{message_id}"
        if update_type in (UpdateTypeEnum.NewMessage, UpdateTypeEnum.UpdatedMessage):
            message_key = (
                "new_message"
                if update_type == UpdateTypeEnum.NewMessage
                else "updated_message"
            )
            message = item.get(message_key) or {}
            message_id = message.get("message_id")
            update_time = item.get("update_time", message.get("time"))
            if not message_id:
                return None
            return f"{update_type}:{message_id}:{update_time}"
        return None

    def _remember_long_poll_update(self, dedup_key: str) -> None:
        self.recent_long_poll_updates.append(dedup_key)
        if len(self.recent_long_poll_updates) > 1000:
            del self.recent_long_poll_updates[:-1000]

    async def get_chat(self, chat_id: str) -> Chat:
        result = await self._make_request("getChat", {"chat_id": chat_id})
        return Chat(**result["chat"])

    async def forward_message(
        self,
        from_chat_id: str,
        message_id: str,
        to_chat_id: str,
        disable_notification: bool = False,
    ) -> MessageId:
        result = await self._make_request(
            "forwardMessage",
            {
                "from_chat_id": from_chat_id,
                "message_id": str(message_id),
                "to_chat_id": to_chat_id,
                "disable_notification": disable_notification,
            },
        )
        result["chat_id"] = to_chat_id
        result["client"] = self
        return MessageId(**result)

    async def edit_message_text(
        self,
        chat_id: str,
        message_id: str,
        text: str,
        parse_mode: Optional[Union[ParseMode, str]] = None,
        metadata: Optional[Metadata] = None,
    ) -> bool:
        payload = {
            "chat_id": chat_id,
            "message_id": str(message_id),
            "text": text,
        }
        self._apply_text_formatting(payload, text, parse_mode, metadata)

        result = await self._make_request(
            "editMessageText",
            payload,
        )
        return not bool(result)

    async def edit_message_keypad(
        self, chat_id: str, message_id: str, inline_keypad: Keypad
    ) -> bool:
        result = await self._make_request(
            "editMessageKeypad",
            {
                "chat_id": chat_id,
                "message_id": str(message_id),
                "inline_keypad": self._serialize_keypad(inline_keypad),
            },
        )
        return not bool(result)

    async def delete_message(self, chat_id: str, message_id: str) -> Any:
        result = await self._make_request(
            "deleteMessage", {"chat_id": chat_id, "message_id": str(message_id)}
        )
        return not bool(result)

    async def set_commands(self, commands: List[Dict[str, str]]) -> bool:
        result = await self._make_request("setCommands", {"bot_commands": commands})
        return not bool(result)

    async def update_bot_endpoints(self, url: str, endpoint_type: str):
        return await self._make_request(
            "updateBotEndpoints", {"url": url, "type": endpoint_type}
        )
    
    async def pin_chat_message(self, chat_id: str, message_id: str, disable_notification: Optional[bool] = False):
        payload = {
            "chat_id": chat_id,
            "message_id": message_id,
            "disable_notification": disable_notification
        }
        return not bool(await self._make_request("pinChatMessage", payload))
    
    async def unpin_chat_message(self, chat_id: str, message_id: str):
        payload = {
            "chat_id": chat_id,
            "message_id": message_id
        }
        return not bool(await self._make_request("unpinChatMessage", payload))
    
    async def unpin_all_chat_messages(self, chat_id: str, message_id: str):
        payload = {
            "chat_id": chat_id,
            "message_id": message_id
        }
        return not bool(await self._make_request("unpinAllChatMessages", payload))

    async def get_chat_administrators(self, chat_id: str):
        return await self._make_request("getChatAdministrators", {"chat_id": chat_id})

    async def get_chat_member_count(self, chat_id: str):
        return await self._make_request("getChatMemberCount", {"chat_id": chat_id})

    async def ban_chat_member(self, chat_id: str, user_id: str):
        return await self._make_request(
            "banChatMember", {"chat_id": chat_id, "user_id": user_id}
        )

    async def unban_chat_member(self, chat_id: str, user_id: str):
        return await self._make_request(
            "unbanChatMember", {"chat_id": chat_id, "user_id": user_id}
        )

    async def get_chat_member(self, chat_id: str, user_id: str):
        return await self._make_request(
            "getChatMember", {"chat_id": chat_id, "user_id": user_id}
        )

    async def promote_chat_member(self, chat_id: str, user_id: str):
        raise NotImplementedError

    async def set_chat_permissions(
        self, chat_id: str, permissions: Optional[list] = None
    ):
        raise NotImplementedError

    async def edit_chat_keypad(
        self,
        chat_id: str,
        keypad_type: ChatKeypadTypeEnum,
        keypad: Optional[Keypad] = None,
    ) -> bool:
        payload = {"chat_id": chat_id, "chat_keypad_type": keypad_type.value}
        if keypad:
            payload["chat_keypad"] = dataclasses.asdict(keypad)
        return not bool(await self._make_request("editChatKeypad", payload))

    def on_update(self, *filters: Filter) -> Callable:
        def decorator(handler: Callable) -> Callable:
            filter_key = str(uuid.uuid4())
            if filter_key not in self.handlers:
                self.handlers[filter_key] = []
            self.handlers[filter_key].append((filters, handler))
            logger.info(
                "Registered handler %s with filters: %s",
                handler.__name__,
                filters,
            )
            return handler

        return decorator
    
    def add_handler(self, handler: Callable, *filters: Filter) -> str:
        """
        Register a new handler with given filters.

        Args:
            handler (Callable): The function to handle updates.
            *filters (Filter): One or more filters that must pass.

        Returns:
            str: Unique handler key (can be used to remove handler later).
        
        Example:
            key = bot.add_handler(my_handler, TextFilter("hello"))
        """
        handler_key = str(uuid.uuid4())
        if handler_key not in self.handlers:
            self.handlers[handler_key] = []
        self.handlers[handler_key].append((filters, handler))
        logger.info(
            "Handler %s added with key %s, filters: %s",
            handler.__name__,
            handler_key,
            filters,
        )
        return handler_key

    def remove_handler(self, handler_key: str, handler: Optional[Callable] = None) -> bool:
        """
        Remove a registered handler.

        Args:
            handler_key (str): The unique key returned by add_handler/on_update.
            handler (Optional[Callable]): Specific handler function to remove.
                                          If None, removes all handlers under the key.

        Returns:
            bool: True if something was removed, False otherwise.

        Example:
            bot.remove_handler(key)
        """
        if handler_key not in self.handlers:
            return False

        if handler:
            before = len(self.handlers[handler_key])
            self.handlers[handler_key] = [
                (filters, h) for filters, h in self.handlers[handler_key] if h != handler
            ]
            after = len(self.handlers[handler_key])
            removed = before != after
            if not self.handlers[handler_key]:  # clean up empty key
                del self.handlers[handler_key]
            return removed
        else:
            del self.handlers[handler_key]
            return True

    def _parse_update(self, item: Dict) -> Optional[Union[Update, InlineMessage]]:
        if not isinstance(item, dict):
            return None
        # Support Rubika inline_message payloads even when "type" is omitted
        if "inline_message" in item and isinstance(item.get("inline_message"), dict):
            im = item["inline_message"]
            try:
                return InlineMessage(
                    sender_id=im.get("sender_id", item.get("sender_id", "")),
                    text=im.get("text", ""),
                    message_id=str(im.get("message_id", item.get("message_id", ""))),
                    chat_id=im.get("chat_id", item.get("chat_id", "")),
                    file=im.get("file"),
                    location=im.get("location"),
                    aux_data=im.get("aux_data"),
                    client=self,
                )
            except Exception:
                logger.exception("Failed to parse nested inline_message: %r", item)
                return None

        update_type = item.get("type")
        if not update_type:
            logger.debug("Skipping update with no type: %r", item)
            return None

        chat_id = item.get("chat_id", "")
        if update_type == UpdateTypeEnum.RemovedMessage:
            return Update(
                client=self,
                type=UpdateTypeEnum.RemovedMessage,
                chat_id=chat_id,
                removed_message_id=str(item.get("removed_message_id", "")),
            )
        elif update_type in [
            UpdateTypeEnum.NewMessage,
            UpdateTypeEnum.UpdatedMessage,
        ]:
            msg_key = (
                "new_message"
                if update_type == UpdateTypeEnum.NewMessage
                else "updated_message"
            )
            msg_data = item.get(msg_key)
            if not msg_data:
                logger.debug("Skipping %s with no message data: %r", msg_key, item)
                return None

            msg_data["message_id"] = str(msg_data.get("message_id", ""))
            try:
                message_obj = Message(**msg_data)
                # message_obj = Message.from_dict(msg_data)
                return Update(
                    type=update_type,
                    chat_id=chat_id,
                    client=self,
                    new_message=(
                        message_obj
                        if update_type == UpdateTypeEnum.NewMessage
                        else None
                    ),
                    updated_message=(
                        message_obj
                        if update_type == UpdateTypeEnum.UpdatedMessage
                        else None
                    ),
                    update_time=item.get("update_time"),
                )
            except Exception as e:
                logger.exception("Failed to parse message: %r", msg_data)
                return None
        elif update_type == "InlineMessage":
            try:
                inline_msg = InlineMessage(
                    sender_id=item.get("sender_id", ""),
                    text=item.get("text", ""),
                    message_id=str(item.get("message_id", "")),
                    chat_id=chat_id,
                    file=item.get("file"),
                    location=item.get("location"),
                    aux_data=item.get("aux_data"),
                    client=self,
                )
                logger.info("Parsed InlineMessage: %s", inline_msg)
                return inline_msg
            except Exception as e:
                logger.exception("Failed to parse InlineMessage: %r", item)
                return None
        else:
            logger.debug("Unhandled update type: %s, data: %r", update_type, item)
            return None

    async def process_update(self, update: Union[Update, InlineMessage]):
        """Run middlewares in order before dispatching the update."""
        async def run_middlewares(index: int):
            if index < len(self.middlewares):
                mw = self.middlewares[index]
                if inspect.iscoroutinefunction(mw):
                    await mw(self, update, lambda: run_middlewares(index + 1))
                else:
                    mw(
                        self,
                        update,
                        lambda: asyncio.create_task(run_middlewares(index + 1)),
                    )
            else:
                await self._dispatch_update(update)

        await run_middlewares(0)

    async def _dispatch_update(self, update: Union[Update, InlineMessage]):
        """Invoke the first matching handler for the provided update."""
        update_type = "InlineMessage" if isinstance(update, InlineMessage) else update.type
        message_id = self._extract_message_id(update)

        # Create a unique key combining message_id and update_type to allow
        # processing both NewMessage and UpdatedMessage for the same message_id
        if isinstance(update, Update) and message_id:
            dedup_key = self._extract_update_key(update)
            if dedup_key in self.processed_messages:
                logger.debug("Skipping duplicate update: %s", dedup_key)
                return
            self.processed_messages.append(dedup_key)
            logger.debug("Processing update: %s", dedup_key)

        loop = asyncio.get_running_loop()

        # 1. Resolve pending bot.ask() waiters first
        chat_id = getattr(update, "chat_id", None)
        if chat_id and chat_id in self._waiters:
            pending = self._waiters.get(chat_id, [])
            for idx, (pred, fut) in enumerate(list(pending)):
                if fut.done():
                    continue
                ok = True
                if pred is not None:
                    res = pred(update)
                    ok = await res if asyncio.iscoroutine(res) else bool(res)
                if ok:
                    pending.pop(idx)
                    if not pending:
                        self._waiters.pop(chat_id, None)
                    fut.set_result(update)
                    self.metrics.record_update(handled=True)
                    return

        async def _run_safe(fn: Callable) -> None:
            try:
                if asyncio.iscoroutinefunction(fn):
                    await fn(self, update)
                else:
                    await loop.run_in_executor(None, fn, self, update)
                self.metrics.record_update(handled=True)
            except Exception as exc:
                self.metrics.record_update(handled=False, failed=True)
                if self.error_handlers:
                    for err_fn in self.error_handlers:
                        try:
                            if asyncio.iscoroutinefunction(err_fn):
                                await err_fn(self, update, exc)
                            else:
                                err_fn(self, update, exc)
                        except Exception:
                            logger.exception("Error inside on_error handler")
                else:
                    logger.exception("Unhandled error in handler %s", getattr(fn, "__name__", repr(fn)))

        handler_found = False
        for filter_key, handler_list in self.handlers.items():
            for filters, handler in handler_list:
                if await self._filters_pass(update, filters):
                    handler_found = True
                    logger.debug("Handler %s matched for update %s", handler.__name__, update_type)
                    asyncio.create_task(_run_safe(handler))
                    return

        if not handler_found:
            self.metrics.record_update(handled=False)
            logger.debug("No handler found for update type: %s", update_type)

    def _extract_message_id(
        self, update: Union[Update, InlineMessage]
    ) -> Optional[str]:
        if isinstance(update, InlineMessage):
            return update.message_id
        if isinstance(update, Update):
            if update.type == UpdateTypeEnum.RemovedMessage:
                return update.removed_message_id
            if update.new_message:
                return update.new_message.message_id
            if update.updated_message:
                return update.updated_message.message_id
        return None

    def _extract_update_key(self, update: Update) -> str:
        message_id = self._extract_message_id(update) or ""
        if update.type == UpdateTypeEnum.RemovedMessage:
            return f"{update.type}:{message_id}"
        message = update.new_message or update.updated_message
        update_time = update.update_time if update.update_time is not None else (
            getattr(message, "time", None) if message else None
        )
        return f"{update.type}:{message_id}:{update_time}"

    async def _filters_pass(
        self, update: Union[Update, InlineMessage], filters: Tuple[Filter, ...]
    ) -> bool:
        update_type = ("InlineMessage" if isinstance(update, InlineMessage) else update.type)

        for f in filters:
            if isinstance(f, type):
                f = f()

            result = await f.check(update)
            logger.debug(
                "Filter %s check for update %s: %s",
                f.__class__.__name__,
                update_type,
                result,
            )
            if not result:
                return False

        logger.debug("All filters passed for update %s", update_type)
        return True

    async def handle_webhook(self, request: web.Request) -> web.Response:
        """Process incoming webhook requests and queue updates for handling."""
        if request.method != "POST":
            logger.error("Invalid method: %s", request.method)
            return web.Response(status=405, text="Method Not Allowed")

        try:
            data = await request.json()
            logger.debug(
                "Webhook payload for %s: %s",
                request.path,
                json.dumps(data, ensure_ascii=False),
            )
            updates = []

            # Handle inline_message
            if "inline_message" in data:
                try:
                    inline_msg = InlineMessage(
                        sender_id=data["inline_message"].get("sender_id", ""),
                        text=data["inline_message"].get("text", ""),
                        message_id=str(data["inline_message"].get("message_id", "")),
                        chat_id=data["inline_message"].get("chat_id", ""),
                        file=data["inline_message"].get("file"),
                        location=data["inline_message"].get("location"),
                        aux_data=data["inline_message"].get("aux_data"),
                        client=self,
                    )
                    logger.info("Received InlineMessage: %s", inline_msg)
                    updates.append(inline_msg)
                except Exception:
                    logger.exception("Failed to parse InlineMessage payload")

            # Handle updates
            elif "update" in data:
                update = self._parse_update(data["update"])
                if update:
                    logger.info("Received Update: %s", update)
                    updates.append(update)

            for update in updates:
                logger.debug("Queuing update for processing: %s", update)
                asyncio.create_task(self.process_update(update))

            return web.json_response({"status": "OK"})
        except json.JSONDecodeError:
            logger.error("Invalid JSON in webhook request")
            return web.json_response(
                {"status": "ERROR", "error": "Invalid JSON"}, status=400
            )
        except Exception as e:
            logger.error("Webhook error for %s: %s", request.path, e)
            return web.json_response({"status": "ERROR", "error": str(e)}, status=500)


    def on_error(self) -> Callable:
        """Register a global error handler ``async def handler(bot, update, exc)``."""
        def decorator(func: Callable) -> Callable:
            self.error_handlers.append(func)
            return func
        return decorator

    def include_router(self, router: Router) -> "BotClient":
        """Attach all handlers, middlewares, and error handlers from a nested Router."""
        for mw in router.iter_middlewares():
            self.middlewares.append(mw)
        for eh in router.iter_error_handlers():
            self.error_handlers.append(eh)
        for entry in router.iter_routes():
            self.add_handler(entry.handler, *entry.filters)
        return self

    async def ask(
        self,
        chat_id: str,
        text: Optional[str] = None,
        *,
        timeout: float = 60.0,
        filter_func: Optional[Callable] = None,
        **send_kwargs: Any,
    ) -> Union[Update, InlineMessage]:
        """Prompt a user in ``chat_id`` and await their next matching reply."""
        if text is not None:
            await self.send_message(chat_id=chat_id, text=text, **send_kwargs)
        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()
        self._waiters.setdefault(chat_id, []).append((filter_func, fut))
        try:
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            waiters = self._waiters.get(chat_id)
            if waiters:
                self._waiters[chat_id] = [(p, f) for (p, f) in waiters if f is not fut]
                if not self._waiters[chat_id]:
                    self._waiters.pop(chat_id, None)

    async def download_file(
        self,
        file_id: str,
        destination: Optional[Union[str, Path]] = None,
        *,
        save_as: Optional[Union[str, Path]] = None,
        resume: bool = True,
        as_bytes: bool = False,
        chunk_size: int = 65536,
        progress: Optional[Callable[[int, Optional[int]], Any]] = None,
        timeout: Optional[Union[int, float]] = None,
    ) -> Union[Path, bytes]:
        """Download a Bot API file reusing the pooled HTTP session with optional byte-range resume or in-memory bytes."""
        await self._ensure_session()
        download_url = await self.get_file(file_id)
        req_timeout = aiohttp.ClientTimeout(total=timeout) if timeout is not None else None

        if as_bytes:
            buf = bytearray()
            async with self.session.get(download_url, timeout=req_timeout) as resp:
                resp.raise_for_status()
                total = resp.content_length
                async for chunk in resp.content.iter_chunked(chunk_size):
                    buf.extend(chunk)
                    if progress is not None:
                        res = progress(len(buf), total)
                        if asyncio.iscoroutine(res):
                            await res
            return bytes(buf)

        target = destination if destination is not None else save_as
        if target is None:
            raise ValueError("download_file() requires `destination` (or `save_as`) unless `as_bytes=True`")
        dest = Path(target)
        dest.parent.mkdir(parents=True, exist_ok=True)
        existing = dest.stat().st_size if (resume and dest.exists()) else 0
        headers: Dict[str, str] = {}
        if existing > 0:
            headers["Range"] = f"bytes={existing}-"

        async with self.session.get(download_url, headers=headers, timeout=req_timeout) as resp:
            if resp.status == 416:
                return dest
            resp.raise_for_status()
            mode = "ab" if (existing > 0 and resp.status == 206) else "wb"
            written = existing if mode == "ab" else 0
            total = resp.content_length + written if resp.content_length is not None else None
            with dest.open(mode) as fh:
                async for chunk in resp.content.iter_chunked(chunk_size):
                    fh.write(chunk)
                    written += len(chunk)
                    if progress is not None:
                        res = progress(written, total)
                        if asyncio.iscoroutine(res):
                            await res
        return dest

    async def iter_updates(self, limit: int = 100, poll_interval: Optional[float] = None):
        """Async generator yielding incoming updates while managing offset pagination cleanly."""
        interval = self.poll_interval if poll_interval is None else float(poll_interval)
        while True:
            data = await self.get_updates(offset_id=self.next_offset_id, limit=limit)
            raw_updates = data.get("updates", []) if isinstance(data, dict) else []
            new_offset = data.get("next_offset_id") if isinstance(data, dict) else None
            if new_offset:
                self.next_offset_id = new_offset
                if self.persist_offset:
                    self._persist_offset_id(new_offset)
            for item in raw_updates:
                parsed = self._parse_update(item)
                if parsed is not None:
                    yield parsed
            if not raw_updates:
                await asyncio.sleep(interval)

    def set_webhook_secret(self, secret: Optional[str]) -> "BotClient":
        """Configure a shared secret verified against ``X-Rubika-Secret`` or ``?secret=``."""
        self._webhook_secret = secret
        return self

    def verify_webhook_secret(self, request: Any) -> bool:
        """Return True if no webhook secret is set or if the request carries the matching secret."""
        if not self._webhook_secret:
            return True
        headers = getattr(request, "headers", {}) or {}
        query = getattr(request, "query", {}) or {}
        provided = headers.get("X-Rubika-Secret") or query.get("secret")
        return bool(provided and hmac.compare_digest(str(provided), str(self._webhook_secret)))

    def health(self, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Return a JSON-serializable health and metrics snapshot."""
        return health_snapshot(self, extra=extra)

    async def run(
        self,
        webhook_url: Optional[str] = None,
        path: Optional[str] = "/webhook",
        host: str = "0.0.0.0",
        port: int = 8080,
    ):
        """Run the client in either webhook or polling mode."""
        self.use_webhook = bool(webhook_url)
        await self.start()
        if self.use_webhook:
            app = web.Application()
            webhook_base = path.rstrip("/")
            app.router.add_post(f"{webhook_base}", self.handle_webhook)
            app.router.add_post(f"{webhook_base}/receiveUpdate", self.handle_webhook)
            app.router.add_post(f"{webhook_base}/receiveInlineMessage", self.handle_webhook)
            app.router.add_post(f"{webhook_base}/receiveQuery", self.handle_webhook)
            app.router.add_post(f"{webhook_base}/getSelectionItem", self.handle_webhook)
            app.router.add_post(f"{webhook_base}/searchSelectionItems", self.handle_webhook)

            webhook_url = f"{webhook_url.rstrip('/')}{webhook_base}"
            for endpoint_type in [
                "ReceiveUpdate",
                "ReceiveInlineMessage",
                "ReceiveQuery",
                "GetSelectionItem",
                "SearchSelectionItems",
            ]:
                response = await self.update_bot_endpoints(webhook_url, endpoint_type)
                logger.info(
                    "Webhook set for %s to %s: %s",
                    endpoint_type,
                    webhook_url,
                    response,
                )

            runner = web.AppRunner(app)
            await runner.setup()
            site = web.TCPSite(runner, host, port)
            await site.start()
            logger.info(
                "Webhook server running at http://%s:%s%s",
                host,
                port,
                webhook_base,
            )
            try:
                while self.running:
                    await asyncio.sleep(1)
            finally:
                await runner.cleanup()
        else:
            while self.running:
                await asyncio.sleep(self.poll_interval)
                try:
                    updates = await self.updater(
                        limit=100, poll_timeout=self.long_poll_timeout
                    )
                    if not updates:
                        continue

                    tasks = []
                    for update in updates:
                        logger.debug("Processing polled update: %s", update)
                        tasks.append(self.process_update(update))

                    if tasks:
                        results = await asyncio.gather(*tasks, return_exceptions=True)
                        for result in results:
                            if isinstance(result, Exception):
                                logger.error("Update processing failed: %s", result)

                except Exception as e:
                    logger.error("Polling error: %s", e)

    async def close(self):
        """Close the underlying HTTP session."""
        await self._close_session()

    async def download_file(
        self,
        file_id: str,
        save_as: Optional[str] = None,
        progress: Optional[Callable[[int, int], None]] = None,
        chunk_size: int = 65536,
        as_bytes: bool = False,
        file_name: Optional[str] = None,
        timeout: Optional[Union[int, float]] = 20.0,
    ) -> Union[str, bytes, None]:
        """
        Downloads a file by file_id.

        Args:
            file_id (str): Unique identifier of the file.
            save_as (Optional[str]): File path to save. Ignored if as_bytes=True.
            progress (Optional[Callable[[int, int], None]]): Optional progress callback.
            chunk_size (int): Download chunk size in bytes.
            as_bytes (bool): If True, returns the content as bytes instead of saving.
            file_name (Optional[str]): File name to save. Ignored if save_as is provided.
            timeout (Optional[Union[int, float]]): Timeout for the download request.
        Returns:
            str: Path to saved file (if as_bytes=False)
            bytes: Content of the file (if as_bytes=True)
        """
        try:
            download_url = await self.get_file(file_id)
        except Exception:
            raise ValueError(f"Invalid file_id: {file_id}")

        if not download_url:
            raise ValueError(f"Invalid download file url: {download_url}")

        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as session:
            async with session.get(download_url) as response:
                if response.status != 200:
                    raise Exception(f"Failed to download file: {response.status}")

                content_type = response.headers.get("Content-Type", "")
                ext = mimetypes.guess_extension(content_type)
                ext = ext if ext else ""
                total_size = int(response.headers.get("Content-Length", 0))
                downloaded = 0

                if as_bytes:
                    content = bytearray()
                    async for chunk in response.content.iter_chunked(chunk_size):
                        content.extend(chunk)
                        downloaded += len(chunk)
                        if progress:
                            try:
                                progress(downloaded, total_size)
                            except Exception:
                                pass
                    return bytes(content)
                else:
                    if save_as is None:
                        save_as = file_name

                    with open(save_as, "wb") as f:
                        async for chunk in response.content.iter_chunked(chunk_size):
                            f.write(chunk)
                            downloaded += len(chunk)
                            if progress:
                                try:
                                    progress(downloaded, total_size)
                                except Exception:
                                    pass

                    return save_as
