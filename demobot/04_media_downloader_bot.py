"""Rubixo Demo Bot 04 — Media Downloader Bot with Byte-Range Resume.

Demonstrates:
- Pooled HTTP `bot.download_file(file_id, path, resume=True, progress=...)`
- Handling incoming file attachments cleanly
- Inline keypad actions
"""
import os
from pathlib import Path
from rubixo.bot import BotClient, Keyboard, ButtonBuilder, filters

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
DOWNLOAD_DIR = Path("downloads")
bot = BotClient(token=TOKEN)


@bot.on_update(filters.command("start"))
async def start_cmd(client: BotClient, update):
    kb = (
        Keyboard()
        .row(ButtonBuilder.file("btn_file", "Send a File"), ButtonBuilder.gallery_image("btn_img", "Send Photo"))
        .build()
    )
    await client.send_message(
        chat_id=update.chat_id,
        text="Send me any file, audio, or image and I will download it with byte-range resume support.",
        chat_keypad=kb,
    )


@bot.on_update(filters.file)
async def on_file_received(client: BotClient, update):
    file_obj = getattr(update.new_message, "file", None)
    if not file_obj or not getattr(file_obj, "file_id", None):
        return

    file_id = file_obj.file_id
    file_name = getattr(file_obj, "file_name", None) or f"{file_id}.bin"
    dest = DOWNLOAD_DIR / file_name

    async def on_progress(done: int, total):
        if total:
            pct = int(done * 100 / total)
            if pct in (25, 50, 75, 100):
                print(f"[DOWNLOAD] {file_name}: {pct}%")

    saved = await client.download_file(file_id, dest, resume=True, progress=on_progress)
    await update.reply(f"Saved `{saved.name}` ({saved.stat().st_size:,} bytes) with resume support.")


if __name__ == "__main__":
    bot.run()
