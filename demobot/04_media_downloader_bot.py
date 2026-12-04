"""Rubixo Demo Bot 04 — Media Downloader Bot with Byte-Range Resume.

Demonstrates:
- Pooled HTTP `bot.download_file(file_id, path, resume=True, progress=...)`
- Safe filename sanitization (prevents directory traversal)
- Handling incoming file attachments with chat keypad shortcuts
"""
import os
import re
from pathlib import Path
from rubixo.bot import BotClient, Keyboard, ButtonBuilder, filters

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
DOWNLOAD_DIR = Path("downloads")
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
bot = BotClient(token=TOKEN)


def sanitize_filename(raw_name: str, fallback_id: str) -> str:
    base = Path(raw_name).name.strip()
    cleaned = SAFE_NAME_RE.sub("_", base).lstrip(".")
    return cleaned or f"{fallback_id}.bin"


@bot.on_error()
async def on_error(client: BotClient, update, exc: Exception):
    print(f"[DOWNLOADER ERROR] chat={getattr(update, 'chat_id', '?')}: {exc!r}")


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
    file_obj = getattr(getattr(update, "new_message", None), "file", None)
    file_id = getattr(file_obj, "file_id", None) if file_obj is not None else None
    if not file_id:
        return

    raw_name = getattr(file_obj, "file_name", None) or f"{file_id}.bin"
    safe_name = sanitize_filename(str(raw_name), str(file_id))
    dest = DOWNLOAD_DIR / safe_name

    async def on_progress(done: int, total):
        if total:
            pct = int(done * 100 / total)
            if pct in (25, 50, 75, 100):
                print(f"[DOWNLOAD] {safe_name}: {pct}%")

    saved_path = Path(await client.download_file(file_id, dest, resume=True, progress=on_progress))
    size_bytes = saved_path.stat().st_size if saved_path.exists() else 0
    await update.reply(f"Saved `{saved_path.name}` ({size_bytes:,} bytes) with resume support.")


if __name__ == "__main__":
    bot.run()
