# Rubixo Demo Bots (`demobot/`)

Seven ready-to-run showcase bots covering **Rubika Bot API v3**, **User Accounts**, **Rubino**, **FSM**, **21-Button Keypads**, **Scheduler**, and **Production Webhooks**.

| File | Description | Key Features |
| :--- | :--- | :--- |
| `01_group_manager_bot.py` | Group Manager & Anti-Link Bot | Nested `Router`, `on_error`, anti-link, `/ban`, `/pin`, `/stats` |
| `02_interactive_shop_fsm_bot.py` | Interactive Store & Checkout Bot | `FSMContext` + WAL `SQLiteStorage`, `Keyboard` & `ButtonBuilder` |
| `03_support_ask_poll_bot.py` | Support Ticket & Poll Bot | `bot.ask()` conversations, `MessageBuilder`, `send_poll` |
| `04_media_downloader_bot.py` | Media Downloader Bot | Pooled `download_file(resume=True)`, progress callbacks |
| `05_rubika_userbot_and_rubino.py` | Rubika Userbot & Rubino Assistant | `Client`, `StringSession`, Rubino profile lookup |
| `06_webhook_metrics_bot.py` | Production Webhook Bot | `aiohttp` webhook, `/health` & `/metrics` observability |
| `07_scheduler_broadcast_bot.py` | Scheduled Broadcast & FSM Bot | `Scheduler`, `set_webhook_secret`, `filters.state()` |

## Quick Run

```bash
export RUBIXO_BOT_TOKEN="YOUR_BOT_TOKEN"
python demobot/01_group_manager_bot.py
```

Or bootstrap a brand-new Rubika bot project via CLI:

```bash
python -m rubixo new my_rubika_bot
```
