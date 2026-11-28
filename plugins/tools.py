import ast
import asyncio
import operator as op
import time

from telethon import events
from telethon.errors import FloodWaitError

from core import client, cmd
from config import Config

# ---------- id / info ----------

@cmd("ايدي", "عرض آيدي المحادثة والعضو", "أدوات")
async def get_id(e):
    text = f"💬 آيدي المحادثة: `{e.chat_id}`"
    r = await e.get_reply_message()
    if r:
        text += f"\n👤 آيدي العضو: `{r.sender_id}`"
    await e.edit(text)


@cmd("معلومات", "معلومات حساب (بالرد أو باليوزر)", "أدوات")
async def info(e):
    arg = e.pattern_match.group(1)
    r = await e.get_reply_message()
    try:
        u = await client.get_entity(arg.strip() if arg else (r.sender_id if r else "me"))
    except Exception as ex:
        return await e.edit(f"❌ {ex}")
    name = " ".join(filter(None, [getattr(u, "first_name", None), getattr(u, "last_name", None)])) \
        or getattr(u, "title", "—")
    await e.edit(
        f"🪪 **معلومات**\n"
        f"الاسم: {name}\n"
        f"اليوزر: @{getattr(u, 'username', None) or '—'}\n"
        f"الآيدي: `{u.id}`\n"
        f"بوت: {'نعم' if getattr(u, 'bot', False) else 'لا'}"
    )


# ---------- calc ----------

_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
        ast.Pow: op.pow, ast.Mod: op.mod, ast.USub: op.neg}


def _ev(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
        return n.value
    if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
        a, b = _ev(n.left), _ev(n.right)
        if isinstance(n.op, ast.Pow) and abs(b) > 100:
            raise ValueError("أس كبير")
        return _OPS[type(n.op)](a, b)
    if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
        return _OPS[type(n.op)](_ev(n.operand))
    raise ValueError("تعبير غير مسموح")


@cmd("حساب", "آلة حاسبة، مثال: +حساب 2*(3+4)", "أدوات")
async def calc(e):
    exp = e.pattern_match.group(1)
    if not exp:
        return await e.edit("اكتب العملية بعد الأمر")
    try:
        await e.edit(f"🧮 `{exp}` = **{_ev(ast.parse(exp, mode='eval').body)}**")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ---------- save ----------

@cmd("حفظ", "حفظ الرسالة المردود عليها في المحفوظات", "أدوات")
async def save(e):
    r = await e.get_reply_message()
    if not r:
        return await e.edit("↩️ رد على رسالة")
    await client.send_message("me", r)
    await e.edit("💾 تم الحفظ")


# ---------- tagall ----------

@cmd("منشن", "منشن الأعضاء (حد أقصى 100)", "المجموعات")
async def tagall(e):
    if e.is_private:
        return await e.edit("للمجموعات فقط")
    text = e.pattern_match.group(1) or "📢"
    await e.delete()
    batch = []

    async def flush():
        while True:
            try:
                await client.send_message(e.chat_id, text + "\n" + " ".join(batch))
                return
            except FloodWaitError as f:
                await asyncio.sleep(f.seconds + 1)

    async for u in client.iter_participants(e.chat_id, limit=100):
        if u.bot or u.deleted:
            continue
        batch.append(f"[{u.first_name or 'عضو'}](tg://user?id={u.id})")
        if len(batch) == 5:
            await flush()
            batch.clear()
            await asyncio.sleep(2)
    if batch:
        await flush()


# ---------- AFK ----------

AFK = {"on": False, "reason": "", "since": 0, "last": {}}


@cmd("غياب", "تفعيل وضع الغياب مع كتابة السبب", "أدوات")
async def afk(e):
    AFK.update(on=True, reason=e.pattern_match.group(1) or "غير متاح حالياً", since=time.time(), last={})
    await e.edit(f"😴 وضع الغياب مفعّل: {AFK['reason']}")


@client.on(events.NewMessage(outgoing=True))
async def afk_off(e):
    if AFK["on"] and not (e.raw_text or "").lower().startswith(f"{Config.PREFIX}غياب"):
        AFK["on"] = False


@client.on(events.NewMessage(incoming=True))
async def afk_reply(e):
    if not AFK["on"] or not (e.is_private or e.mentioned):
        return
    sender = await e.get_sender()
    if getattr(sender, "bot", False):
        return
    now = time.time()
    if now - AFK["last"].get(e.chat_id, 0) < 300:
        return
    AFK["last"][e.chat_id] = now
    mins = int((now - AFK["since"]) // 60)
    await e.reply(f"😴 أنا غائب منذ {mins} دقيقة\n📝 {AFK['reason']}")
