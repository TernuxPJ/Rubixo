"""Rubixo Demo Bot 10 — Zero-Token Offline Handler Testing with FakeBot.

Run directly with zero network or bot token:
    python demobot/10_offline_testing_demo.py
"""
import asyncio
import tempfile
from pathlib import Path
from rubixo.testing import FakeBot, make_message


async def sample_handler(bot: FakeBot, update) -> None:
    text = update.new_message.text or ""
    if text.startswith("/start"):
        await bot.send_message(update.chat_id, "Welcome! What is your name?")
        reply = await bot.ask(update.chat_id, "Enter your name:")
        await bot.send_message(update.chat_id, f"Nice to meet you, {reply.new_message.text}!")


async def run_demo() -> None:
    bot = FakeBot()
    bot.queue_reply(make_message("Muvixo", chat_id="c_demo", sender_id="u_1", bot=bot))
    bot.register_fake_file("file_demo", b"Rubixo offline test payload")

    upd = make_message("/start", chat_id="c_demo", sender_id="u_1", bot=bot)
    await sample_handler(bot, upd)

    with tempfile.TemporaryDirectory() as td:
        saved = await bot.download_file("file_demo", Path(td) / "demo.txt", resume=True)
        assert saved.read_bytes() == b"Rubixo offline test payload"

    assert len(bot.calls) == 4
    print("FakeBot calls recorded:", [c.method for c in bot.calls])
    print("Health snapshot:", bot.health({"mode": "offline-demo"}))
    print("Prometheus metrics sample:\n" + bot.metrics.to_prometheus().splitlines()[0])


if __name__ == "__main__":
    asyncio.run(run_demo())
