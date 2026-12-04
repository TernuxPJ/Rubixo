"""Rubixo Demo Bot 01 — Full-Featured Group Manager & Anti-Link Bot.

Demonstrates:
- Modular nested Router (`admin_router`, `mod_router`) with `@router.command(...)`
- Inline button callbacks (`filters.button(...)`)
- Global `@bot.on_error()` exception handler
- Anti-link moderation using `rubixo.utils.is_rubika_link`
- Group commands: `/start`, `/rules`, `/pin`, `/ban`, `/unban`, `/stats`
"""
import os
import re
from rubixo.bot import BotClient, Router, Keyboard, ButtonBuilder, MessageBuilder, filters
from rubixo.utils import is_rubika_link

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
bot = BotClient(token=TOKEN)

admin_router = Router("admin")
mod_router = Router("moderation")

URL_RE = re.compile(r"https?://|t\.me/|rubika\.ir/", re.IGNORECASE)
RULES_TEXT = (
    "Group Rules:\n"
    "1. Be respectful to all members.\n"
    "2. No spam or unauthorized links.\n"
    "3. Keep discussions on-topic."
)


@bot.on_error()
async def handle_errors(client: BotClient, update, exc: Exception):
    print(f"[ERROR] chat={getattr(update, 'chat_id', '?')}: {exc!r}")


@admin_router.command("start")
async def on_start(client: BotClient, update):
    kb = (
        Keyboard()
        .row(
            ButtonBuilder.simple("btn_rules", "View Rules"),
            ButtonBuilder.simple("btn_stats", "Bot Stats"),
        )
        .row(ButtonBuilder.link("btn_docs", "Rubixo Docs", "https://ternuxpj.github.io/Rubixo/"))
        .build()
    )
    await (
        MessageBuilder()
        .bold("Rubixo Group Manager")
        .line()
        .text("Add me to your group as an admin to enable anti-link protection and moderation commands.")
        .inline_keypad(kb)
        .send(client, update.chat_id)
    )


@admin_router.on_update(filters.button("btn_rules"))
@admin_router.command("rules")
async def on_rules(client: BotClient, update):
    await update.reply(RULES_TEXT)


@admin_router.command("pin")
async def on_pin(client: BotClient, update):
    reply_id = getattr(update.new_message, "reply_to_message_id", None)
    if not reply_id:
        await update.reply("Reply to a message with `/pin` to pin it.")
        return
    await client.pin_chat_message(update.chat_id, reply_id)
    await update.reply("Message pinned.")


@admin_router.command("ban")
async def on_ban(client: BotClient, update):
    parts = (getattr(update.new_message, "text", None) or "").split()
    if len(parts) < 2:
        await update.reply("Usage: `/ban <user_id>`")
        return
    await client.ban_chat_member(update.chat_id, parts[1])
    await update.reply(f"User `{parts[1]}` has been banned.")


@admin_router.command("unban")
async def on_unban(client: BotClient, update):
    parts = (getattr(update.new_message, "text", None) or "").split()
    if len(parts) < 2:
        await update.reply("Usage: `/unban <user_id>`")
        return
    await client.unban_chat_member(update.chat_id, parts[1])
    await update.reply(f"User `{parts[1]}` has been unbanned.")


@admin_router.on_update(filters.button("btn_stats"))
@admin_router.command("stats")
async def on_stats(client: BotClient, update):
    snap = client.metrics.snapshot()
    await update.reply(
        f"Uptime: {snap['uptime_seconds']}s | Handled: {snap['updates_handled']} | Errors: {snap['updates_failed']}"
    )


@mod_router.on_update(filters.text)
async def anti_link_guard(client: BotClient, update):
    msg = getattr(update, "new_message", None)
    if msg is None:
        return
    text = (msg.text or "").strip()
    if not text or text.startswith("/"):
        return
    if is_rubika_link(text) or URL_RE.search(text):
        await client.delete_message(update.chat_id, msg.message_id)
        await client.send_message(
            chat_id=update.chat_id,
            text="Links are not allowed in this group.",
        )


admin_router.include_router(mod_router)
bot.include_router(admin_router)

if __name__ == "__main__":
    bot.run()
