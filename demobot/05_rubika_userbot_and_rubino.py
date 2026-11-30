"""Rubixo Demo Bot 05 — Rubika Userbot & Rubino Social Assistant.

Demonstrates:
- Rubika User `Client` with portable `StringSession`
- Real-time message update handlers (`.ping`, `.me`, `.rubino`, `.chats`)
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

    if text == ".ping":
        await update.reply("**Pong!** Running Rubixo Userbot on Rubika")

    elif text == ".me":
        me = await client.get_me()
        await update.reply(f"Account: {me.user.first_name} (@{me.user.username or 'none'})")

    elif text == ".rubino":
        profile = await client.rubino.get_my_profile_info()
        await update.reply(f"Rubino Profile loaded: {profile}")

    elif text == ".chats":
        dialogs = await client.get_chats(limit=10)
        await update.reply(f"Loaded {len(dialogs.chats)} recent chats.")


if __name__ == "__main__":
    print("Starting Rubixo Userbot & Rubino Assistant...")
    client.run()
