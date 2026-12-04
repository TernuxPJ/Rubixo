# Rubixo v1.3.0 Demo Bots (10 Complete Examples)

Ten complete, production-ready demo bots covering every major capability of **Rubixo**:

| File | Demonstrates | Required Env Vars |
| :--- | :--- | :--- |
| `01_group_manager_bot.py` | Nested `Router` + `@router.command()`, inline button callbacks (`filters.button`), anti-link guard, `/pin`, `/ban`, `/unban`, `/stats` | `RUBIXO_BOT_TOKEN` |
| `02_interactive_shop_fsm_bot.py` | `FSMContext` + `SQLiteStorage` (WAL), fluent `Keyboard` & `ButtonBuilder` (StringPicker, NumberPicker, Calendar, Location), Persian/Arabic digits | `RUBIXO_BOT_TOKEN` |
| `03_support_ask_poll_bot.py` | Conversational `await bot.ask()`, `MessageBuilder`, native `send_poll`, global `on_error` | `RUBIXO_BOT_TOKEN`, optional `RUBIXO_ADMIN_CHAT_ID` |
| `04_media_downloader_bot.py` | Pooled `download_file(..., resume=True, progress=...)` with byte-range resume & safe filename sanitization | `RUBIXO_BOT_TOKEN` |
| `05_rubika_userbot_and_rubino.py` | Rubika User `Client` with `StringSession`, `.help`/`.ping`/`.me`/`.rubino`/`.chats` (`get_chats(limit=10)`) | Optional `RUBIXO_SESSION` |
| `06_webhook_metrics_bot.py` | `aiohttp.web` webhook server, constant-time `set_webhook_secret`, `/health`, `/metrics` (JSON), and `/metrics/prometheus` | `RUBIXO_BOT_TOKEN`, optional `RUBIXO_WEBHOOK_SECRET` |
| `07_scheduler_broadcast_bot.py` | Async `Scheduler` (`@scheduler.every`), `filters.state()`, `/start`, `/broadcast` & `/cancel` | `RUBIXO_BOT_TOKEN`, optional `RUBIXO_CHANNEL_ID` |
| `08_plugin_middleware_bot.py` | Custom `Plugin` + `PluginMeta`, global `@bot.middleware()` timing, and `TTLMemoryStorage` expiring FSM states | `RUBIXO_BOT_TOKEN` |
| `09_rich_formatting_and_keypads_bot.py` | Full `MessageBuilder` rich text formatting + all native Rubika `ButtonBuilder` keypad widgets | `RUBIXO_BOT_TOKEN` |
| `10_offline_testing_demo.py` | Zero-token offline handler testing with `FakeBot`, `make_message()`, `queue_reply()`, `download_file()`, `health()`, and `to_prometheus()` | None (runs offline!) |

## Run Any Demo Bot
```bash
export RUBIXO_BOT_TOKEN="YOUR_BOT_TOKEN"
python demobot/01_group_manager_bot.py

# Or run the offline testing demo right now with zero token:
python demobot/10_offline_testing_demo.py
```
