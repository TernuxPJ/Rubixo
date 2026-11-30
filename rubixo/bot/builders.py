"""Fluent Keyboard, Button, and Message builders for the Rubika Bot API v3."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from .enums import (
    ButtonCalendarTypeEnum,
    ButtonLinkTypeEnum,
    ButtonLocationTypeEnum,
    ButtonSelectionGetEnum,
    ButtonSelectionSearchEnum,
    ButtonSelectionTypeEnum,
    ButtonTextboxTypeKeypadEnum,
    ButtonTextboxTypeLineEnum,
    ButtonTypeEnum,
    ChatKeypadTypeEnum,
)
from .models import (
    AuxData,
    Button,
    ButtonCalendar,
    ButtonLink,
    ButtonLocation,
    ButtonNumberPicker,
    ButtonSelection,
    ButtonSelectionItem,
    ButtonStringPicker,
    ButtonTextbox,
    JoinChannelData,
    Keypad,
    KeypadRow,
    Location,
)


# ---------------------------------------------------------------------------
# Markdown / Text Formatting Helpers
# ---------------------------------------------------------------------------
def bold(text: str) -> str:
    return f"**{text}**"


def italic(text: str) -> str:
    return f"__{text}__"


def code(text: str) -> str:
    return f"`{text}`"


def pre(text: str, lang: str = "") -> str:
    return f"```{lang}\n{text}\n```"


def strike(text: str) -> str:
    return f"~~{text}~~"


def underline(text: str) -> str:
    return f"--{text}--"


def spoiler(text: str) -> str:
    return f"||{text}||"


def quote(text: str) -> str:
    return "\n".join(f"> {line}" for line in text.splitlines())


def link(label: str, url: str) -> str:
    return f"[{label}]({url})"


def mention(label: str, user_id: str) -> str:
    return f"[{label}]({user_id})"


# ---------------------------------------------------------------------------
# ButtonBuilder — Covers all 21 documented Rubika Bot API button types
# ---------------------------------------------------------------------------
class ButtonBuilder:
    """Ergonomic factory for every Rubika Bot API button type."""

    @staticmethod
    def simple(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.SIMPLE, button_text=text)

    @staticmethod
    def link(button_id: str, text: str, url: str) -> Button:
        return Button(
            id=button_id,
            type=ButtonTypeEnum.LINK,
            button_text=text,
            button_link=ButtonLink(type=ButtonLinkTypeEnum.URL, link_url=url),
        )

    @staticmethod
    def join_channel(button_id: str, text: str, username: str, ask_join: bool = True) -> Button:
        return Button(
            id=button_id,
            type=ButtonTypeEnum.LINK,
            button_text=text,
            button_link=ButtonLink(
                type=ButtonLinkTypeEnum.JoinChannel,
                joinchannel_data=JoinChannelData(username=username.lstrip("@"), ask_join=ask_join),
            ),
        )

    @staticmethod
    def selection(
        button_id: str,
        text: str,
        selection_id: str,
        items: List[Union[ButtonSelectionItem, Dict[str, Any]]],
        *,
        title: Optional[str] = None,
        columns_count: int = 1,
        is_multi_selection: bool = False,
        search_type: ButtonSelectionSearchEnum = ButtonSelectionSearchEnum.Local,
        get_type: ButtonSelectionGetEnum = ButtonSelectionGetEnum.Local,
        selection_type: ButtonSelectionTypeEnum = ButtonSelectionTypeEnum.TextOnly,
    ) -> Button:
        norm_items = [
            it if isinstance(it, ButtonSelectionItem) else ButtonSelectionItem(**it)
            for it in items
        ]
        return Button(
            id=button_id,
            type=ButtonTypeEnum.SELECTION,
            button_text=text,
            button_selection=ButtonSelection(
                selection_id=selection_id,
                search_type=search_type,
                get_type=get_type,
                items=norm_items,
                is_multi_selection=is_multi_selection,
                columns_count=str(columns_count),
                title=title or text,
            ),
        )

    @staticmethod
    def calendar(
        button_id: str,
        text: str,
        *,
        title: Optional[str] = None,
        calendar_type: ButtonCalendarTypeEnum = ButtonCalendarTypeEnum.DatePersian,
        default_value: Optional[str] = None,
        min_year: Optional[str] = None,
        max_year: Optional[str] = None,
    ) -> Button:
        is_persian = calendar_type == ButtonCalendarTypeEnum.DatePersian
        return Button(
            id=button_id,
            type=ButtonTypeEnum.CALENDAR,
            button_text=text,
            button_calendar=ButtonCalendar(
                default_value=(default_value.replace("/", "-") if default_value else ("1405-01-01" if is_persian else "2026-01-01")),
                type=calendar_type,
                min_year=str(min_year) if min_year is not None else ("1400" if is_persian else "2024"),
                max_year=str(max_year) if max_year is not None else ("1410" if is_persian else "2030"),
                title=title or text,
            ),
        )

    @staticmethod
    def number_picker(
        button_id: str,
        text: str,
        min_value: int,
        max_value: int,
        *,
        default_value: Optional[int] = None,
        title: Optional[str] = None,
    ) -> Button:
        return Button(
            id=button_id,
            type=ButtonTypeEnum.NumberPicker,
            button_text=text,
            button_number_picker=ButtonNumberPicker(
                min_value=str(min_value),
                max_value=str(max_value),
                default_value=str(default_value if default_value is not None else min_value),
                title=title or text,
            ),
        )

    @staticmethod
    def string_picker(
        button_id: str,
        text: str,
        items: List[str],
        *,
        default_value: Optional[str] = None,
        title: Optional[str] = None,
    ) -> Button:
        return Button(
            id=button_id,
            type=ButtonTypeEnum.StringPicker,
            button_text=text,
            button_string_picker=ButtonStringPicker(
                items=items,
                default_value=default_value or (items[0] if items else None),
                title=title or text,
            ),
        )

    @staticmethod
    def textbox(
        button_id: str,
        text: str,
        *,
        title: Optional[str] = None,
        placeholder: Optional[str] = None,
        default_value: Optional[str] = None,
        multiline: bool = False,
        numeric: bool = False,
    ) -> Button:
        return Button(
            id=button_id,
            type=ButtonTypeEnum.Textbox,
            button_text=text,
            button_textbox=ButtonTextbox(
                type_line=ButtonTextboxTypeLineEnum.MultiLine if multiline else ButtonTextboxTypeLineEnum.SingleLine,
                type_keypad=ButtonTextboxTypeKeypadEnum.NUMBER if numeric else ButtonTextboxTypeKeypadEnum.STRING,
                place_holder=placeholder,
                title=title or text,
                default_value=default_value,
            ),
        )

    @staticmethod
    def location(
        button_id: str,
        text: str,
        *,
        latitude: float = 35.6892,
        longitude: float = 51.3890,
        mode: ButtonLocationTypeEnum = ButtonLocationTypeEnum.PICKER,
        title: Optional[str] = None,
    ) -> Button:
        default_loc = Location(latitude=str(latitude), longitude=str(longitude))
        return Button(
            id=button_id,
            type=ButtonTypeEnum.LOCATION,
            button_text=text,
            button_location=ButtonLocation(
                default_pointer_location=default_loc,
                type=mode,
                title=title or text,
            ),
        )

    @staticmethod
    def payment(button_id: str, text: str, payment_id: str, description: Optional[str] = None) -> Button:
        if not payment_id or not str(payment_id).strip():
            raise ValueError("ButtonBuilder.payment() requires a non-empty payment_id")
        return Button(
            id=button_id,
            type=ButtonTypeEnum.PAYMENT,
            button_text=text,
            aux_data=AuxData(start_id=str(payment_id), button_id=description or button_id),
        )

    @staticmethod
    def camera_image(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.CameraImage, button_text=text)

    @staticmethod
    def camera_video(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.CameraVideo, button_text=text)

    @staticmethod
    def gallery_image(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.GalleryImage, button_text=text)

    @staticmethod
    def gallery_video(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.GalleryVideo, button_text=text)

    @staticmethod
    def file(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.FILE, button_text=text)

    @staticmethod
    def audio(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.AUDIO, button_text=text)

    @staticmethod
    def record_audio(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.RecordAudio, button_text=text)

    @staticmethod
    def my_phone_number(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.MyPhoneNumber, button_text=text)

    @staticmethod
    def ask_phone_number(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.AskMyPhoneNumber, button_text=text)

    @staticmethod
    def my_location(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.MyLocation, button_text=text)

    @staticmethod
    def ask_location(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.AskLocation, button_text=text)

    @staticmethod
    def barcode(button_id: str, text: str) -> Button:
        return Button(id=button_id, type=ButtonTypeEnum.BARCODE, button_text=text)


# ---------------------------------------------------------------------------
# Keyboard — Fluent Keypad Builder
# ---------------------------------------------------------------------------
class Keyboard:
    """Fluent builder for Rubika inline or chat keypads.

    Example:
        kb = (
            Keyboard()
            .row(ButtonBuilder.simple("buy", "Buy Now"), ButtonBuilder.simple("info", "Info"))
            .row(ButtonBuilder.link("site", "Docs", "https://ternuxpj.github.io/Rubixo/"))
            .resize(True)
            .build()
        )
    """

    def __init__(self, *, resize_keyboard: bool = True, on_time_keyboard: bool = False) -> None:
        self._rows: List[KeypadRow] = []
        self._resize = resize_keyboard
        self._one_time = on_time_keyboard

    def row(self, *buttons: Button) -> "Keyboard":
        if buttons:
            self._rows.append(KeypadRow(buttons=list(buttons)))
        return self

    def add(self, button: Button) -> "Keyboard":
        if not self._rows:
            self._rows.append(KeypadRow(buttons=[button]))
        else:
            self._rows[-1].buttons.append(button)
        return self

    def resize(self, enabled: bool = True) -> "Keyboard":
        self._resize = enabled
        return self

    def one_time(self, enabled: bool = True) -> "Keyboard":
        self._one_time = enabled
        return self

    def build(self) -> Keypad:
        return Keypad(
            rows=list(self._rows),
            resize_keyboard=self._resize,
            on_time_keyboard=self._one_time,
        )


# ---------------------------------------------------------------------------
# MessageBuilder — Fluent Message Composition
# ---------------------------------------------------------------------------
class MessageBuilder:
    """Fluent message composer for text, formatting, keypads, and reply targets."""

    def __init__(self, initial_text: str = "") -> None:
        self._parts: List[str] = [initial_text] if initial_text else []
        self._inline_keypad: Optional[Keypad] = None
        self._chat_keypad: Optional[Keypad] = None
        self._remove_chat_keypad: bool = False
        self._reply_to: Optional[str] = None
        self._disable_notification: bool = False
        self._parse_mode: Optional[str] = "Markdown"

    def text(self, value: str) -> "MessageBuilder":
        self._parts.append(value)
        return self

    def line(self, value: str = "") -> "MessageBuilder":
        self._parts.append(f"{value}\n")
        return self

    def bold(self, value: str) -> "MessageBuilder":
        self._parts.append(bold(value))
        return self

    def italic(self, value: str) -> "MessageBuilder":
        self._parts.append(italic(value))
        return self

    def code(self, value: str) -> "MessageBuilder":
        self._parts.append(code(value))
        return self

    def pre(self, value: str, lang: str = "") -> "MessageBuilder":
        self._parts.append(pre(value, lang))
        return self

    def link(self, label: str, url: str) -> "MessageBuilder":
        self._parts.append(link(label, url))
        return self

    def inline_keypad(self, keypad: Union[Keypad, Keyboard]) -> "MessageBuilder":
        self._inline_keypad = keypad.build() if isinstance(keypad, Keyboard) else keypad
        return self

    def chat_keypad(self, keypad: Union[Keypad, Keyboard]) -> "MessageBuilder":
        self._chat_keypad = keypad.build() if isinstance(keypad, Keyboard) else keypad
        self._remove_chat_keypad = False
        return self

    def remove_chat_keypad(self) -> "MessageBuilder":
        self._chat_keypad = None
        self._remove_chat_keypad = True
        return self

    def reply_to(self, message_id: str) -> "MessageBuilder":
        self._reply_to = message_id
        return self

    def silent(self, enabled: bool = True) -> "MessageBuilder":
        self._disable_notification = enabled
        return self

    def parse_mode(self, mode: Optional[str]) -> "MessageBuilder":
        self._parse_mode = mode
        return self

    def render(self) -> str:
        return "".join(self._parts).strip()

    def to_kwargs(self, chat_id: str) -> Dict[str, Any]:
        kwargs: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": self.render(),
            "disable_notification": self._disable_notification,
            "parse_mode": self._parse_mode,
        }
        if self._reply_to:
            kwargs["reply_to_message_id"] = self._reply_to
        if self._inline_keypad is not None:
            kwargs["inline_keypad"] = self._inline_keypad
        if self._chat_keypad is not None:
            kwargs["chat_keypad"] = self._chat_keypad
            kwargs["chat_keypad_type"] = ChatKeypadTypeEnum.NEW
        elif self._remove_chat_keypad:
            kwargs["chat_keypad_type"] = ChatKeypadTypeEnum.REMOVE
        return kwargs

    async def send(self, bot: Any, chat_id: str) -> Any:
        return await bot.send_message(**self.to_kwargs(chat_id))


__all__ = [
    "ButtonBuilder",
    "Keyboard",
    "MessageBuilder",
    "bold",
    "italic",
    "code",
    "pre",
    "strike",
    "underline",
    "spoiler",
    "quote",
    "link",
    "mention",
]
