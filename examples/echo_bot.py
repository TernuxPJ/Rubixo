from rubixo import BotClient
from rubixo.bot import filters
from rubixo.bot.models import Update

app = BotClient("bot-token")


@app.on_update(filters.text, filters.private)
async def echo(client, update: Update):
    await update.reply(update.new_message.text)


app.run() # Automatically start()
