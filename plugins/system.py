import time
from core import client, cmd, HELP
from config import Config

START = time.time()
BOT = {"username": None}


def uptime():
    s = int(time.time() - START)
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{d}d {h}h {m}m {s}s"


@cmd("فحص", "قياس سرعة الاستجابة", "النظام")
async def ping(e):
    t = time.time()
    await e.edit("🏓")
    await e.edit(f"🏓 **Pong!** `{(time.time() - t) * 1000:.0f}ms`")


@cmd("حالة", "التأكد أن السورس يعمل", "النظام")
async def alive(e):
    me = await client.get_me()
    await e.edit(
        f"✅ **Nova Userbot يعمل**\n"
        f"👤 {me.first_name}\n"
        f"⏱ مدة التشغيل: `{uptime()}`\n"
        f"🔧 البادئة: `{Config.PREFIX}`"
    )


@cmd("الاوامر", "عرض قائمة الأوامر", "النظام")
async def help_cmd(e):
    # إن وُجد بوت مساعد نعرض الأزرار، وإلا نعرض نصاً
    if BOT["username"]:
        try:
            res = await client.inline_query(BOT["username"], "help")
            await res[0].click(e.chat_id, reply_to=e.reply_to_msg_id)
            return await e.delete()
        except Exception:
            pass
    lines = ["📚 **قائمة الأوامر**\n"]
    for cat, items in HELP.items():
        lines.append(f"**▪️ {cat}**")
        for p, h in items:
            lines.append(f"`{Config.PREFIX}{p}` — {h}")
        lines.append("")
    await e.edit("\n".join(lines))
