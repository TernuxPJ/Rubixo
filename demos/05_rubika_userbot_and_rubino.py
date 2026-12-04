"""Rubixo Demo Bot 05 — Rubika Userbot & Rubino Social Assistant.

Demonstrates:
- Rubika User `Client` with portable `StringSession`
- Real-time message update handlers (`.help`, `.ping`, `.me`, `.rubino`, `.chats`)
- Rubino profile lookup via `client.rubino.get_my_profile_info()`
"""
import os
from rubixo import Client, filters
from rubixo.sessions import StringSession
from rubixo.types import Update

SESSION_STR = os.environ.get("RUBIXO_SESSION", "")
SESSION_NAME = StringSession(SESSION_STR) if SESSION_STR else "rubixo_userbot"

client = Client(name=SESSION_NAME)


@client.on_message_updates(filters.text)
async def userbot_commands(update: Update):
    text = (update.raw_text or "").strip()

    if text == ".help":
        await update.reply(
            "**Rubixo Userbot Commands:**\n"
            "- `.ping` — Check responsiveness\n"
            "- `.me` — Show current account info\n"
            "- `.rubino` — Fetch your Rubino profile\n"
            "- `.chats` — Count your recent chats"
        )
    elif text == ".ping":
        await update.reply("**Pong!** Running Rubixo Userbot on Rubika")
    elif text == ".me":
        me = await client.get_me()
        user = getattr(me, "user", None)
        first_name = getattr(user, "first_name", "Unknown")
        username = getattr(user, "username", None) or "none"
        await update.reply(f"Account: {first_name} (@{username})")
    elif text == ".rubino":
        profile = await client.rubino.get_my_profile_info()
        await update.reply(f"Rubino Profile loaded: {profile}")
    elif text == ".chats":
        dialogs = await client.get_chats(limit=10)
        chats = getattr(dialogs, "chats", None) or []
        await update.reply(f"Loaded {len(chats)} recent chats.")


if __name__ == "__main__":
    print("Starting Rubixo Userbot & Rubino Assistant...")
    client.run()
