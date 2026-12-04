"""Rubixo Demo Bot 06 — Production Webhook Server with /health, /metrics & Prometheus.

Demonstrates:
- `aiohttp.web` webhook server wired to `bot.handle_webhook` with constant-time secret verification
- Built-in `/health`, `/metrics` (JSON), and `/metrics/prometheus` (Prometheus 0.0.4 text) endpoints
- Graceful startup & shutdown hooks
"""
import os
from aiohttp import web
from rubixo.bot import BotClient, filters

TOKEN = os.environ.get("RUBIXO_BOT_TOKEN", "YOUR_BOT_TOKEN")
WEBHOOK_SECRET = os.environ.get("RUBIXO_WEBHOOK_SECRET", "")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8080"))

bot = BotClient(token=TOKEN, use_webhook=True)
if WEBHOOK_SECRET:
    bot.set_webhook_secret(WEBHOOK_SECRET)


@bot.on_update(filters.command("start"))
async def on_start(client: BotClient, update):
    await update.reply("Rubixo Webhook Bot is online and healthy!")


async def health_handler(request: web.Request) -> web.Response:
    return web.json_response(bot.health({"service": "rubixo-webhook-demo"}))


async def metrics_handler(request: web.Request) -> web.Response:
    return web.json_response(bot.metrics.snapshot())


async def prometheus_handler(request: web.Request) -> web.Response:
    return web.Response(
        text=bot.metrics.to_prometheus(),
        content_type="text/plain; version=0.0.4; charset=utf-8",
    )


async def on_startup(app: web.Application) -> None:
    await bot.start()


async def on_cleanup(app: web.Application) -> None:
    await bot.stop()


def create_app() -> web.Application:
    app = web.Application()
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    app.router.add_post("/webhook", bot.handle_webhook)
    app.router.add_get("/health", health_handler)
    app.router.add_get("/metrics", metrics_handler)
    app.router.add_get("/metrics/prometheus", prometheus_handler)
    return app


if __name__ == "__main__":
    web.run_app(create_app(), host=HOST, port=PORT)
