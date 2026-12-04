"""Rubixo Demo Bot 02 — Interactive Shop & Checkout Bot with FSM (SQLite WAL).

Demonstrates:
- `FSMContext` + `SQLiteStorage` (concurrent-safe WAL persistence)
- Fluent `Keyboard` + `ButtonBuilder` (Simple, StringPicker, NumberPicker, Calendar, Location)
- Handles NewMessage, InlineMessage, Location, Persian/Arabic digits, and `/cancel`
"""
import os
import re
from rubixo.bot import BotClient, Keyboard, ButtonBuilder, MessageBuilder, filters
from rubixo.fsm import FSMContext, State, StatesGroup, SQLiteStorage

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
bot = BotClient(token=TOKEN)
storage = SQLiteStorage("shop_orders.sqlite3")

PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


class OrderFlow(StatesGroup):
    choosing_product = State()
    choosing_quantity = State()
    choosing_delivery = State()


CATALOG = {
    "Pro Plan": 19,
    "Team Plan": 49,
    "Enterprise": 129,
}


def extract_update_info(update):
    """Safely extract (chat_id, sender_id, text, location) from Update or InlineMessage."""
    chat_id = getattr(update, "chat_id", None) or ""
    msg = getattr(update, "new_message", None) or getattr(update, "updated_message", None)
    if msg is not None:
        sender = getattr(msg, "sender_id", None) or chat_id
        text = getattr(msg, "text", None) or ""
        loc = getattr(msg, "location", None)
    else:
        sender = getattr(update, "sender_id", None) or chat_id
        text = getattr(update, "text", None) or ""
        loc = getattr(update, "location", None)
    return str(chat_id), str(sender), str(text).strip(), loc


def fsm_for(update) -> FSMContext:
    chat_id, sender, _, _ = extract_update_info(update)
    return FSMContext(storage, chat_id, sender)


@bot.on_error()
async def on_error(client: BotClient, update, exc: Exception):
    print(f"[SHOP BOT ERROR] {exc!r}")


@bot.on_update(filters.command("start"))
async def start_shop(client: BotClient, update):
    ctx = fsm_for(update)
    await ctx.set_state(OrderFlow.choosing_product)

    kb = (
        Keyboard()
        .row(
            ButtonBuilder.string_picker(
                "pick_plan",
                "Select Plan",
                list(CATALOG.keys()),
                title="Choose a Subscription",
            )
        )
        .row(ButtonBuilder.simple("btn_cancel", "Cancel"))
        .build()
    )
    await (
        MessageBuilder()
        .bold("Welcome to Rubixo Store")
        .line()
        .text("Step 1/3 — Choose a plan from the picker below (or send its name):")
        .chat_keypad(kb)
        .send(client, update.chat_id)
    )


@bot.on_update(filters.command("cancel"))
async def cancel_order(client: BotClient, update):
    ctx = fsm_for(update)
    await ctx.clear()
    await (
        MessageBuilder()
        .text("Order cancelled. Send /start anytime to begin again.")
        .remove_chat_keypad()
        .send(client, update.chat_id)
    )


@bot.on_update()
async def handle_flow(client: BotClient, update):
    chat_id, _, text, loc = extract_update_info(update)
    if not chat_id:
        return

    ctx = fsm_for(update)
    if text.lower() in ("cancel", "/cancel"):
        await ctx.clear()
        await (
            MessageBuilder()
            .text("Order cancelled. Send /start anytime to begin again.")
            .remove_chat_keypad()
            .send(client, chat_id)
        )
        return

    state = await ctx.get_state()

    if state == OrderFlow.choosing_product:
        if text not in CATALOG:
            await client.send_message(
                chat_id=chat_id,
                text=f"Please choose one of: {', '.join(CATALOG.keys())}",
            )
            return
        await ctx.update_data(product=text, unit_price=CATALOG[text])
        await ctx.set_state(OrderFlow.choosing_quantity)
        kb = (
            Keyboard()
            .row(ButtonBuilder.number_picker("pick_qty", "Select Quantity", 1, 20, default_value=1))
            .row(ButtonBuilder.simple("btn_cancel", "Cancel"))
            .build()
        )
        await client.send_message(
            chat_id=chat_id,
            text=f"Selected **{text}** (${CATALOG[text]}). Step 2/3 — Pick quantity (1-20):",
            chat_keypad=kb,
        )

    elif state == OrderFlow.choosing_quantity:
        norm = text.translate(PERSIAN_DIGITS)
        match = re.search(r"\d+", norm)
        qty = int(match.group(0)) if match else 0
        if not (1 <= qty <= 20):
            await client.send_message(chat_id=chat_id, text="Please pick or enter a number between 1 and 20.")
            return
        await ctx.update_data(quantity=qty)
        await ctx.set_state(OrderFlow.choosing_delivery)
        kb = (
            Keyboard()
            .row(ButtonBuilder.calendar("pick_date", "Delivery Date"))
            .row(ButtonBuilder.location("pick_loc", "Delivery Location"))
            .row(ButtonBuilder.simple("btn_cancel", "Cancel"))
            .build()
        )
        await client.send_message(
            chat_id=chat_id,
            text=f"Quantity set to **{qty}**. Step 3/3 — Pick a delivery date, share location, or type your address:",
            chat_keypad=kb,
        )

    elif state == OrderFlow.choosing_delivery:
        if loc is not None:
            lat = getattr(loc, "latitude", None) or (loc.get("latitude") if isinstance(loc, dict) else "?")
            lon = getattr(loc, "longitude", None) or (loc.get("longitude") if isinstance(loc, dict) else "?")
            delivery = f"Location ({lat}, {lon})"
        elif text:
            delivery = text
        else:
            await client.send_message(chat_id=chat_id, text="Please pick a date, share a location, or type your address.")
            return

        data = await ctx.update_data(delivery=delivery)
        total = data["unit_price"] * data["quantity"]
        await ctx.clear()
        await (
            MessageBuilder()
            .bold("Order Confirmed!")
            .line()
            .line(f"Product: {data['product']}")
            .line(f"Quantity: {data['quantity']}")
            .line(f"Delivery: {data['delivery']}")
            .bold(f"Total: ${total}")
            .remove_chat_keypad()
            .send(client, chat_id)
        )


if __name__ == "__main__":
    bot.run()
