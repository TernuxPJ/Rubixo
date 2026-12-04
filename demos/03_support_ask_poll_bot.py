"""Rubixo Demo Bot 03 — Support Ticket & Poll Bot using `bot.ask()`.

Demonstrates:
- Conversational `await bot.ask(chat_id, prompt, timeout=60)` without manual state wiring
- Rich formatting with `MessageBuilder`
- Creating native Rubika Polls via `send_poll`
"""
import asyncio
import os
from rubixo.bot import BotClient, MessageBuilder, filters

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
ADMIN_CHAT_ID = os.environ.get("RUBIXO_ADMIN_CHAT_ID", "")
bot = BotClient(token=TOKEN)


@bot.on_error()
async def on_error(client: BotClient, update, exc: Exception):
    print(f"[SUPPORT BOT ERROR] chat={getattr(update, 'chat_id', '?')}: {exc!r}")


@bot.on_update(filters.command("start"))
async def on_start(client: BotClient, update):
    await (
        MessageBuilder()
        .bold("Rubixo Support Desk")
        .line()
        .text("Send /ticket to open a support ticket, or /poll to create a quick feedback poll.")
        .send(client, update.chat_id)
    )


@bot.on_update(filters.command("ticket"))
async def open_ticket(client: BotClient, update):
    chat_id = update.chat_id
    try:
        name_upd = await client.ask(chat_id, "What is your full name?", timeout=60)
        subject_upd = await client.ask(chat_id, "Briefly describe your issue:", timeout=120)
    except asyncio.TimeoutError:
        await client.send_message(chat_id=chat_id, text="Ticket timed out. Send /ticket to try again.")
        return

    name = getattr(getattr(name_upd, "new_message", None), "text", None) or "Anonymous"
    issue = getattr(getattr(subject_upd, "new_message", None), "text", None) or "-"

    summary = (
        MessageBuilder()
        .bold("New Support Ticket")
        .line()
        .line(f"From: {name}")
        .line(f"Issue: {issue}")
    )
    await summary.send(client, chat_id)
    if ADMIN_CHAT_ID:
        await summary.send(client, ADMIN_CHAT_ID)


@bot.on_update(filters.command("poll"))
async def create_poll(client: BotClient, update):
    await client.send_poll(
        chat_id=update.chat_id,
        question="Which Rubixo feature do you use most?",
        options=["Official Bot API", "User Client (Async/Sync)", "Scheduler & FSM", "Rubino API"],
    )


if __name__ == "__main__":
    bot.run()
