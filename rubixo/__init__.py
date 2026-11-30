from .sessions import SQLiteSession, StringSession
from .client import Client
from .rubino import Rubino
from .scheduler import Scheduler, ScheduledJob
from . import types, utils, filters, exceptions, enums, sync, fsm, metrics, health, testing, scheduler
from .bot import BotClient, Router, Keyboard, ButtonBuilder, MessageBuilder
from . import bot
from .fsm import (
    State,
    StatesGroup,
    FSMContext,
    MemoryStorage,
    TTLMemoryStorage,
    JSONFileStorage,
    SQLiteStorage,
)
from .metrics import MetricsRegistry
from .health import health_snapshot
from .plugins import Plugin, PluginManager, PluginMeta

__author__ = 'Muvixo'
__version__ = '1.2.0'
__license__ = 'GNU Lesser General Public License v3 (LGPLv3)'
__welcome__ = (
    f'Welcome to Rubixo (version {__version__})\n'
    'Rubixo is free software and comes with ABSOLUTELY NO WARRANTY. Licensed\n'
    f'under the terms of the {__license__}.\n\n'
)
