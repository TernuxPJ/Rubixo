<p align="center">
  <img src="site/assets/icon-512.png" alt="Rubixo Logo" width="128" />
</p>

<h1 align="center">Rubixo</h1>

<p align="center">
  Complete Async &amp; Sync Python SDK for <strong>Rubika</strong>, the <strong>Official Bot API v3</strong>, <strong>Rubino</strong>, and <strong>Voice Chat</strong>.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-1.2.0-378eff?style=for-the-badge&labelColor=0b0d13" alt="Version" />
  <img src="https://img.shields.io/badge/Python-3.8+-51c672?style=for-the-badge&labelColor=0b0d13" alt="Python" />
  <img src="https://img.shields.io/badge/Platform-Rubika%20%26%20Rubino-f5ae39?style=for-the-badge&labelColor=0b0d13" alt="Platform" />
</p>

<p align="center">
  <a href="https://ternuxpj.github.io/Rubixo/"><strong>Documentation Portal</strong></a> ·
  <a href="https://ternuxpj.github.io/Rubixo/examples/"><strong>Interactive Examples</strong></a> ·
  <a href="demobot/"><strong>7 Demo Bots</strong></a>
</p>

---

## Installation

```bash
pip install --upgrade git+https://github.com/TernuxPJ/Rubixo.git
```

Or on Windows with Python 3.12:

```powershell
py -3.12 -m pip install --upgrade --force-reinstall git+https://github.com/TernuxPJ/Rubixo.git
```

---

## Quick Start (Bot API v3)

```python
import os
from rubixo.bot import BotClient, ButtonBuilder, Keyboard, MessageBuilder, filters

bot = BotClient(token=os.environ["RUBIXO_BOT_TOKEN"])

@bot.on_update(filters.commands("start"))
async def on_start(client: BotClient, update):
    kb = (
        Keyboard(resize_keyboard=True)
        .row(ButtonBuilder.simple("btn_check", "📊 استعلام"))
        .build()
    )
    await (
        MessageBuilder()
        .bold("سلام! خوش آمدید")
        .line("از دکمه زیر استفاده کنید:")
        .chat_keypad(kb)
        .send(client, update.chat_id)
    )

@bot.on_update(filters.button("btn_check"))
async def on_check(client: BotClient, update):
    await update.reply(f"دکمه انتخاب شد: {update.button_id}")

bot.run()
```

> **Polling vs. Webhook Tip:** On Rubika Bot API v3, `chat_keypad` button clicks are delivered in both **Polling** (`getUpdates`) and **Webhook** modes. `inline_keypad` callbacks require Webhook mode (`use_webhook=True` with `ReceiveInlineMessage`). Both modes expose `update.button_id` and work seamlessly with `filters.button(...)`.

---

## Core Features

- **Complete Rubika Ecosystem:** Native support for User Accounts (`Client`), Official Bot API v3 (`BotClient`), Rubino (`Rubino`), and Voice Chat.
- **Fluent Keypad & Message Builders:** `Keyboard`, `ButtonBuilder`, and `MessageBuilder` supporting Simple, Link, JoinChannel, Selection, Calendar, NumberPicker, StringPicker, Location, Textbox, Payment, and Barcode buttons.
- **Typed `AuxData` & Direct `update.button_id`:** Automatic coercion of `aux_data` dicts into `AuxData`, unified `update.button_id` property on `Message`, `Update`, and `InlineMessage`, nested `inline_message` parsing, and enhanced `filters.button(...)` (exact ID, list of IDs, or regex).
- **Resilient Polling & Clean Gateway Recovery:** Safe 10s default long-poll timeout with automatic HTML/nginx gateway error sanitization and silent exponential backoff on transient `getUpdates` 502/503/504 responses.
- **FSM, Routers & Scheduler:** Declarative `FSMContext` (`MemoryStorage`, `TTLMemoryStorage`, `JSONFileStorage`, `SQLiteStorage` WAL), modular `Router`, `bot.ask()` conversations, async `Scheduler`, and webhook `/health` & `/metrics`.

---

## License & Maintainer

Created and maintained by **Muvixo** (`@TernuxPJ`) under the **LGPLv3 License**.
