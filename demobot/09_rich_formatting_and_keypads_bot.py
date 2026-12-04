"""Rubixo Demo Bot 09 — Rich Formatting & Full Keypad Builder Showcase.

Demonstrates:
- All `MessageBuilder` helpers (bold, italic, underline, strike, spoiler, code, pre, quote, link)
- Full `Keyboard` + `ButtonBuilder` showcase (Simple, Link, Location, NumberPicker, StringPicker, Calendar, Barcode, File, GalleryImage)
"""
import os
from rubixo.bot import BotClient, Keyboard, ButtonBuilder, MessageBuilder, filters

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
bot = BotClient(token=TOKEN)


@bot.on_update(filters.command("start", "format"))
async def show_formatting(client: BotClient, update):
    await (
        MessageBuilder()
        .bold("Rubixo v1.3.0 Rich Formatting")
        .line()
        .italic("Clean fluent builder with zero manual markdown escaping.")
        .line()
        .text("Inline ")
        .code("pip install rubixo")
        .text(" and ")
        .strike("old boilerplate")
        .text(" -> ")
        .underline("modern async SDK")
        .line()
        .spoiler("Hidden spoiler text")
        .line()
        .quote("Built for Rubika Bot API v3, Userbots, and Rubino.")
        .line()
        .link("Rubixo Documentation", "https://ternuxpj.github.io/Rubixo/")
        .send(client, update.chat_id)
    )


@bot.on_update(filters.command("keypads"))
async def show_all_keypads(client: BotClient, update):
    kb = (
        Keyboard()
        .row(
            ButtonBuilder.simple("btn_ok", "Simple Button"),
            ButtonBuilder.link("btn_url", "Open Docs", "https://ternuxpj.github.io/Rubixo/"),
        )
        .row(
            ButtonBuilder.string_picker("btn_str", "Pick Option", ["Alpha", "Beta", "Gamma"]),
            ButtonBuilder.number_picker("btn_num", "Pick Number", 1, 100, default_value=10),
        )
        .row(
            ButtonBuilder.calendar("btn_cal", "Pick Date"),
            ButtonBuilder.location("btn_loc", "Share Location"),
        )
        .row(
            ButtonBuilder.barcode("btn_qr", "Scan QR / Barcode"),
            ButtonBuilder.file("btn_file", "Upload File"),
            ButtonBuilder.gallery_image("btn_img", "Pick Photo"),
        )
        .build()
    )
    await (
        MessageBuilder()
        .bold("Full Rubika Keypad Showcase")
        .line()
        .text("Tap any button below to test native Rubika keypad widgets.")
        .chat_keypad(kb)
        .send(client, update.chat_id)
    )


if __name__ == "__main__":
    bot.run()
