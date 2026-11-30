"""Utility script to validate rubixo imports."""

import importlib
import sys


def run_import(statement: str) -> None:
    """Execute an import statement and raise if it fails."""
    namespace = {}
    try:
        exec(statement, namespace)
        print(f"SUCCESS: {statement}")
    except Exception as exc:  # pragma: no cover - diagnostic only
        print(f"FAILED: {statement} -> {exc}", file=sys.stderr)
        raise


MODULES = [
    "rubixo",
    "rubixo.bot",
    "rubixo.bot.models",
    "rubixo.bot.enums",
    "rubixo.bot.filters",
    "rubixo.bot.exceptions",
    "rubixo.filters",
    "rubixo.enums",
    "rubixo.types",
    "rubixo.utils",
    "rubixo.exceptions",
    "rubixo.sync",
]

IMPORT_STATEMENTS = [
    "from rubixo import Client, BotClient, SQLiteSession, StringSession, Rubino, types, utils, filters, exceptions, enums, sync, bot",
    "from rubixo.bot import BotClient as BotClientAlias, filters as bot_filters, enums as bot_enums, models as bot_models, exceptions as bot_exceptions",
    "from rubixo.bot.models import (JoinChannelData, ButtonLink, OpenChatData, Button, KeypadRow, Keypad, Chat, InlineMessage, Message, MessageId, ForwardedFrom, Location, AuxData, PollStatus, Poll, Sticker, ContactMessage, LiveLocation, DictLike, ButtonTypeEnum)",
]


def main() -> None:
    for module_name in MODULES:
        importlib.import_module(module_name)
        print(f"SUCCESS: importlib.import_module('{module_name}')")

    for statement in IMPORT_STATEMENTS:
        run_import(statement)


if __name__ == "__main__":
    main()