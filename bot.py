"""البوت المساعد: يعرض قائمة الأوامر بأزرار (Inline)."""
from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession
from config import Config
from core import HELP
from plugins import system


def _cats():
    rows, row = [], []
    for c in HELP:
        row.append(Button.inline(c, data=f"cat:{c}".encode()))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return rows


async def start_bot(owner_id):
    bot = TelegramClient(StringSession(), Config.API_ID, Config.API_HASH)
    await bot.start(bot_token=Config.BOT_TOKEN)
    system.BOT["username"] = (await bot.get_me()).username

    @bot.on(events.NewMessage(pattern="/start"))
    async def start(e):
        if e.sender_id != owner_id:
            return await e.reply("هذا بوت خاص 🔒")
        await e.reply("📚 **قائمة الأوامر**", buttons=_cats())

    @bot.on(events.InlineQuery)
    async def inline(e):
        if e.sender_id != owner_id:
            return
        await e.answer([e.builder.article(
            "المساعدة", text="📚 **قائمة الأوامر**", buttons=_cats())])

    @bot.on(events.CallbackQuery)
    async def cb(e):
        if e.sender_id != owner_id:
            return await e.answer("🔒 ليس لك", alert=True)
        data = e.data.decode()
        if data == "back":
            return await e.edit("📚 **قائمة الأوامر**", buttons=_cats())
        cat = data.split(":", 1)[1]
        body = "\n".join(f"`{Config.PREFIX}{p}` — {h}" for p, h in HELP.get(cat, []))
        await e.edit(f"**▪️ {cat}**\n\n{body}", buttons=[Button.inline("⬅️ رجوع", b"back")])

    return bot
