"""Rubixo Demo Bot 07 — Scheduled Broadcast & FSM State Filter Bot.

Demonstrates:
- Built-in `Scheduler` (`@scheduler.every(minutes=30)`)
- Webhook secret key verification (`bot.set_webhook_secret(...)`)
- `filters.state(storage, target_state)` for declarative FSM routing
- `/start`, `/broadcast`, and `/cancel` commands
"""
import os
from rubixo import Scheduler
from rubixo.bot import BotClient, MessageBuilder, filters
from rubixo.fsm import FSMContext, MemoryStorage, State, StatesGroup

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
CHANNEL_CHAT_ID = os.environ.get("RUBIXO_CHANNEL_ID", "")

bot = BotClient(token=TOKEN)
bot.set_webhook_secret(os.environ.get("RUBIXO_WEBHOOK_SECRET", "change-me-secret"))
scheduler = Scheduler()
storage = MemoryStorage()


class Broadcast(StatesGroup):
    waiting_text = State()


@bot.on_error()
async def on_error(client: BotClient, update, exc: Exception):
    print(f"[SCHEDULER BOT ERROR] chat={getattr(update, 'chat_id', '?')}: {exc!r}")


@scheduler.every(minutes=30)
async def periodic_heartbeat():
    if CHANNEL_CHAT_ID:
        snap = bot.metrics.snapshot()
        await (
            MessageBuilder()
            .bold("Rubixo Periodic Status")
            .line()
            .text(f"Uptime: {snap['uptime_seconds']}s | Handled updates: {snap['updates_handled']}")
            .send(bot, CHANNEL_CHAT_ID)
        )


@bot.on_start()
async def on_bot_start(client: BotClient):
    await scheduler.start()


@bot.on_shutdown()
async def on_bot_stop(client: BotClient):
    await scheduler.stop()


@bot.on_update(filters.command("start"))
async def on_start(client: BotClient, update):
    await update.reply("Send /broadcast to queue a message, or /cancel to abort.")


@bot.on_update(filters.command("cancel"))
async def cancel_broadcast(client: BotClient, update):
    ctx = FSMContext(storage, update.chat_id, update.new_message.sender_id)
    await ctx.clear()
    await update.reply("Broadcast cancelled.")


@bot.on_update(filters.command("broadcast"))
async def ask_broadcast(client: BotClient, update):
    ctx = FSMContext(storage, update.chat_id, update.new_message.sender_id)
    await ctx.set_state(Broadcast.waiting_text)
    await update.reply("Send the message you want to broadcast (or /cancel):")


@bot.on_update(filters.state(storage, Broadcast.waiting_text))
async def send_broadcast(client: BotClient, update):
    ctx = FSMContext(storage, update.chat_id, update.new_message.sender_id)
    await ctx.clear()
    text = getattr(getattr(update, "new_message", None), "text", None) or ""
    if CHANNEL_CHAT_ID and text:
        await client.send_message(chat_id=CHANNEL_CHAT_ID, text=text)
    await update.reply(f"Broadcast queued: {text}")


if __name__ == "__main__":
    bot.run()
