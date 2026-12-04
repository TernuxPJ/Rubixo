"""Rubixo Demo Bot 08 — Plugins, Middleware & Expiring TTL FSM Storage.

Demonstrates:
- Custom `Plugin` + `PluginMeta` registered via `PluginManager`
- Global `@bot.middleware()` for request timing and logging
- `TTLMemoryStorage` (auto-expiring FSM states) + `JSONFileStorage`
"""
import os
import time
from rubixo.bot import BotClient, filters
from rubixo.fsm import FSMContext, State, StatesGroup, TTLMemoryStorage
from rubixo.plugins import Plugin, PluginMeta

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
bot = BotClient(token=TOKEN)
ttl_storage = TTLMemoryStorage(ttl_seconds=300)


class QuickFeedback(StatesGroup):
    waiting_note = State()


class GreetingPlugin(Plugin):
    meta = PluginMeta(
        name="greeting_plugin",
        version="1.0.0",
        description="Adds /hello and /about commands via Rubixo Plugin API",
    )

    def setup(self, client: BotClient) -> None:
        @client.on_update(filters.command("hello"))
        async def on_hello(c: BotClient, update):
            await update.reply("Hello from GreetingPlugin!")

        @client.on_update(filters.command("about"))
        async def on_about(c: BotClient, update):
            await update.reply(f"Plugin: {self.meta.name} v{self.meta.version}")


@bot.middleware()
async def timing_middleware(client: BotClient, update, call_next):
    started = time.perf_counter()
    try:
        return await call_next(client, update)
    finally:
        ms = (time.perf_counter() - started) * 1000.0
        print(f"[MW] chat={getattr(update, 'chat_id', '?')} handled in {ms:.2f} ms")


@bot.on_update(filters.command("feedback"))
async def ask_feedback(client: BotClient, update):
    ctx = FSMContext(ttl_storage, update.chat_id, update.new_message.sender_id)
    await ctx.set_state(QuickFeedback.waiting_note)
    await update.reply("Send your feedback within 5 minutes (TTLMemoryStorage auto-expires after 300s):")


@bot.on_update(filters.state(ttl_storage, QuickFeedback.waiting_note))
async def save_feedback(client: BotClient, update):
    ctx = FSMContext(ttl_storage, update.chat_id, update.new_message.sender_id)
    await ctx.clear()
    await update.reply(f"Thanks for your feedback: {update.new_message.text}")


GreetingPlugin(bot).setup(bot)

if __name__ == "__main__":
    bot.run()
