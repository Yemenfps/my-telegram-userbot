# -*- coding: utf-8 -*-
"""
سورس تيليجرام عربي (يوزربوت + بوت مساعد) - Telethon

التثبيت:     pip install telethon deep-translator
توليد جلسة:  python source.py session
التشغيل:     python source.py

المتغيرات:
  API_ID, API_HASH   من my.telegram.org
  STRING_SESSION     من أمر session
  BOT_TOKEN          من @BotFather (اختياري لكنه مطلوب للوحة التحكم)

كل الأوامر تبدأ بنقطة، مثال:  .فحص   |   اكتب .الاوامر لعرض القائمة
"""
import os
import re
import sys
import json
import time
import glob
import random
import asyncio
import importlib.util

from telethon import TelegramClient, events, Button
from telethon.tl import types
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.functions.contacts import BlockRequest, UnblockRequest

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
SESSION = os.getenv("STRING_SESSION", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# ---------- توليد StringSession ----------
if len(sys.argv) > 1 and sys.argv[1] == "session":
    _id = int(input("API_ID: "))
    _hash = input("API_HASH: ")

    async def _gen():
        async with TelegramClient(StringSession(), _id, _hash) as c:
            print("\nSTRING_SESSION:\n", c.session.save())
            print("\nلا تشارك هذا الكود مع أي أحد!")

    asyncio.run(_gen())
    sys.exit()

client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)
bot = TelegramClient("assistant", API_ID, API_HASH)

# ---------- الإعدادات المحفوظة ----------
DATA_FILE = "data.json"
S = {
    "muted": [],            # المكتومون في الخاص
    "away": False,          # وضع الغياب
    "away_msg": "أنا غير متواجد حالياً، سأرد عليك لاحقاً 🌙",
    "block_private": False, # كتم الخاص لغير جهات الاتصال
    "save_ttl": False,      # حفظ الوسائط الذاتية التدمير
    "orig": None,           # الاسم والنبذة الأصليان
}
RUN = {"owner": None, "start": time.time(), "replied": set(), "parrot": set()}


def load():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                S.update(json.load(f))
        except Exception as ex:
            print("تعذر قراءة الإعدادات:", ex)


def save():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, indent=2)


def cmd(p):
    """أمر يبدأ بنقطة ويُكتب من حسابك فقط"""
    return events.NewMessage(outgoing=True, pattern=re.compile(r"^\." + p + r"$", re.S))


def uptime():
    s = int(time.time() - RUN["start"])
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{h}س {m}د {s}ث"


def onoff(v):
    return "🟢 مفعل" if v else "🔴 معطل"


async def get_stats():
    users = groups = chans = 0
    async for d in client.iter_dialogs():
        if d.is_user:
            users += 1
        elif d.is_group:
            groups += 1
        elif d.is_channel:
            chans += 1
    return users, groups, chans


async def target_user(e):
    """المستهدف: صاحب الرسالة المردود عليها، أو الطرف الآخر في الخاص"""
    if e.is_reply:
        r = await e.get_reply_message()
        return r.sender_id if r else None
    if e.is_private:
        return e.chat_id
    return None


# =====================================================
#                   قائمة الأوامر
# =====================================================
HELP = """📖 **قائمة الأوامر** (كلها تبدأ بنقطة)

**⚙️ عامة**
`.فحص` ⟶ البنج ووقت التشغيل
`.احصائيات` ⟶ عدد الخاص والمجموعات والقنوات
`.ايدي` ⟶ ايدي المستخدم/الدردشة (بالرد أو بدونه)
`.معلومات` ⟶ معلومات مستخدم (بالرد أو في الخاص)
`.حذف` ⟶ حذف الرسالة المردود عليها
`.تنظيف 10` ⟶ حذف آخر رسائلك (حتى 100)
`.حفظ` ⟶ حفظ الرسالة المردود عليها في المحفوظات
`.تثبيت` / `.الغاء_تثبيت` ⟶ تثبيت أو إلغاء تثبيت الرد

**🔕 الكتم والحظر (الخاص)**
`.كتم` ⟶ كتم شخص (بالرد، أو داخل محادثته الخاصة)
`.الغاء_كتم` ⟶ إلغاء الكتم
`.المكتومين` ⟶ عرض المكتومين
`.كتم_الخاص` ⟶ كتم كل من ليس في جهات اتصالك
`.فتح_الخاص` ⟶ إيقاف الكتم العام
`.حظر` / `.الغاء_حظر` ⟶ حظر أو إلغاء حظر

**🌙 الغياب والحفظ**
`.غياب` أو `.غياب نص الرد` ⟶ رد تلقائي في الخاص
`.حضور` ⟶ إيقاف الغياب
`.حفظ_ذاتي` / `.ايقاف_حفظ_ذاتي` ⟶ حفظ الوسائط ذاتية التدمير

**🌐 أدوات**
`.ترجمة` أو `.ترجمة en` ⟶ ترجمة الرد (الافتراضي عربي)
`.اذاعة النص` ⟶ إذاعة للمجموعات (بفاصل 3 ثواني)
`.اسم الاسم_الجديد` ⟶ تغيير اسمك
`.نبذة النص` ⟶ تغيير النبذة
`.استعادة_الاسم` ⟶ استرجاع الاسم والنبذة الأصليين

**🎮 تسلية**
`.نرد` `.سهم` `.سلة` `.كرة` `.بولينج` `.سلوت`
`.كتابة نص` ⟶ كتابة متحركة
`.قلوب` ⟶ قلوب متحركة
`.حب` ⟶ نسبة الحب (بالرد)
`.تكرار 3 نص` ⟶ تكرار الرسالة (حتى 10)
`.عكس نص` ⟶ عكس النص
`.تقليد` ⟶ تكرار كلام شخص في الدردشة (بالرد على رسالته)
`.ايقاف_تقليد` ⟶ إيقاف التقليد في الدردشة
"""


@client.on(cmd(r"الاوامر"))
async def help_cmd(e):
    await e.edit(HELP)


# =====================================================
#                    أوامر عامة
# =====================================================
@client.on(cmd(r"فحص"))
async def ping(e):
    t = time.time()
    await e.edit("⏳")
    await e.edit(f"🏓 البنج: {round((time.time() - t) * 1000)}ms\n⏱ التشغيل: {uptime()}")


@client.on(cmd(r"احصائيات"))
async def stats(e):
    await e.edit("⏳ جاري الحساب...")
    u, g, c = await get_stats()
    await e.edit(f"📊 **الإحصائيات**\n👤 خاص: {u}\n👥 مجموعات: {g}\n📢 قنوات: {c}")


@client.on(cmd(r"ايدي"))
async def get_id(e):
    if e.is_reply:
        r = await e.get_reply_message()
        await e.edit(f"🆔 المستخدم: `{r.sender_id}`\n💬 الدردشة: `{e.chat_id}`")
    else:
        await e.edit(f"💬 ايدي الدردشة: `{e.chat_id}`")


@client.on(cmd(r"معلومات"))
async def user_info(e):
    uid = await target_user(e)
    if uid is None:
        return await e.edit("↩️ رد على رسالة المستخدم أو استخدم الأمر في الخاص")
    try:
        u = await client.get_entity(uid)
        name = " ".join(x for x in [getattr(u, "first_name", ""), getattr(u, "last_name", "")] if x)
        await e.edit(
            f"👤 **معلومات**\n"
            f"الاسم: {name or '—'}\n"
            f"المعرف: @{u.username if getattr(u, 'username', None) else '—'}\n"
            f"الايدي: `{u.id}`\n"
            f"بوت: {'نعم' if getattr(u, 'bot', False) else 'لا'}\n"
            f"جهة اتصال: {'نعم' if getattr(u, 'contact', False) else 'لا'}"
        )
    except Exception as ex:
        await e.edit(f"❌ تعذر جلب المعلومات: {ex}")


@client.on(cmd(r"حذف"))
async def delete(e):
    if e.is_reply:
        r = await e.get_reply_message()
        try:
            await r.delete()
        except Exception:
            pass
    await e.delete()


@client.on(cmd(r"تنظيف(?: (\d+))?"))
async def purge(e):
    n = min(int(e.pattern_match.group(1) or 10), 100)
    msgs = await client.get_messages(e.chat_id, from_user="me", limit=n + 1)
    await client.delete_messages(e.chat_id, msgs)


@client.on(cmd(r"حفظ"))
async def save_msg(e):
    if not e.is_reply:
        return await e.edit("↩️ رد على الرسالة المراد حفظها")
    r = await e.get_reply_message()
    try:
        await client.forward_messages("me", r)
        await e.edit("✅ تم الحفظ في الرسائل المحفوظة")
    except Exception as ex:
        await e.edit(f"❌ تعذر الحفظ: {ex}")
    await asyncio.sleep(2)
    await e.delete()


@client.on(cmd(r"تثبيت"))
async def pin(e):
    if not e.is_reply:
        return await e.edit("↩️ رد على الرسالة المراد تثبيتها")
    r = await e.get_reply_message()
    try:
        await client.pin_message(e.chat_id, r)
        await e.edit("📌 تم التثبيت")
    except Exception as ex:
        await e.edit(f"❌ لا تملك صلاحية التثبيت: {ex}")


@client.on(cmd(r"الغاء_تثبيت"))
async def unpin(e):
    if not e.is_reply:
        return await e.edit("↩️ رد على الرسالة المثبتة")
    r = await e.get_reply_message()
    try:
        await client.unpin_message(e.chat_id, r)
        await e.edit("✅ تم إلغاء التثبيت")
    except Exception as ex:
        await e.edit(f"❌ تعذر إلغاء التثبيت: {ex}")


# =====================================================
#                 الكتم والحظر (الخاص)
# =====================================================
@client.on(cmd(r"كتم"))
async def mute(e):
    uid = await target_user(e)
    if uid is None:
        return await e.edit("↩️ رد على رسالة الشخص أو استخدم الأمر في محادثته الخاصة")
    if uid == RUN["owner"]:
        return await e.edit("❌ لا يمكنك كتم نفسك")
    if uid not in S["muted"]:
        S["muted"].append(uid)
        save()
    await e.edit(f"🔕 تم كتم `{uid}`: سيتم حذف رسائله في الخاص تلقائياً")


@client.on(cmd(r"الغاء_كتم"))
async def unmute(e):
    uid = await target_user(e)
    if uid is None:
        return await e.edit("↩️ رد على رسالة الشخص أو استخدم الأمر في محادثته الخاصة")
    if uid in S["muted"]:
        S["muted"].remove(uid)
        save()
        await e.edit(f"🔔 تم إلغاء كتم `{uid}`")
    else:
        await e.edit("ℹ️ هذا الشخص غير مكتوم")


@client.on(cmd(r"المكتومين"))
async def muted_list(e):
    if not S["muted"]:
        return await e.edit("ℹ️ لا يوجد مكتومون")
    lines = [f"{i}. [{u}](tg://user?id={u})" for i, u in enumerate(S["muted"], 1)]
    await e.edit("🔕 **المكتومون:**\n" + "\n".join(lines))


@client.on(cmd(r"كتم_الخاص"))
async def block_private_on(e):
    S["block_private"] = True
    save()
    await e.edit("🔕 تم تفعيل كتم الخاص: تُحذف رسائل كل من ليس في جهات اتصالك")


@client.on(cmd(r"فتح_الخاص"))
async def block_private_off(e):
    S["block_private"] = False
    save()
    await e.edit("🔔 تم إيقاف كتم الخاص")


@client.on(cmd(r"حظر"))
async def block(e):
    uid = await target_user(e)
    if uid is None or uid == RUN["owner"]:
        return await e.edit("↩️ رد على رسالة الشخص أو استخدم الأمر في محادثته الخاصة")
    try:
        await client(BlockRequest(await client.get_input_entity(uid)))
        await e.edit(f"⛔ تم حظر `{uid}`")
    except Exception as ex:
        await e.edit(f"❌ تعذر الحظر: {ex}")


@client.on(cmd(r"الغاء_حظر"))
async def unblock(e):
    uid = await target_user(e)
    if uid is None:
        return await e.edit("↩️ رد على رسالة الشخص أو استخدم الأمر في محادثته الخاصة")
    try:
        await client(UnblockRequest(await client.get_input_entity(uid)))
        await e.edit(f"✅ تم إلغاء حظر `{uid}`")
    except Exception as ex:
        await e.edit(f"❌ تعذر إلغاء الحظر: {ex}")


# =====================================================
#              الغياب والحفظ الذاتي
# =====================================================
@client.on(cmd(r"غياب(?: (.+))?"))
async def away_on(e):
    if e.pattern_match.group(1):
        S["away_msg"] = e.pattern_match.group(1)
    S["away"] = True
    RUN["replied"].clear()
    save()
    await e.edit(f"✅ تم تفعيل الغياب\nنص الرد: {S['away_msg']}")


@client.on(cmd(r"حضور"))
async def away_off(e):
    S["away"] = False
    save()
    await e.edit("✅ تم إيقاف الغياب")


@client.on(cmd(r"حفظ_ذاتي"))
async def ttl_on(e):
    S["save_ttl"] = True
    save()
    await e.edit("✅ تم تفعيل حفظ الوسائط ذاتية التدمير (تصلك في الرسائل المحفوظة)")


@client.on(cmd(r"ايقاف_حفظ_ذاتي"))
async def ttl_off(e):
    S["save_ttl"] = False
    save()
    await e.edit("✅ تم إيقاف حفظ الوسائط ذاتية التدمير")


@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def incoming_private(e):
    sid = e.sender_id
    # حساب تيليجرام الرسمي (أكواد الدخول) لا يُمس أبداً
    if sid == 777000:
        return

    # 1) المكتومون: حذف محلي (بدون حذفها عند المرسل)
    if sid in S["muted"]:
        try:
            await client.delete_messages(e.chat_id, [e.id], revoke=False)
        except Exception:
            pass
        return

    sender = await e.get_sender()
    if sender is None or getattr(sender, "bot", False):
        return

    # 2) كتم الخاص لغير جهات الاتصال
    if S["block_private"] and not getattr(sender, "contact", False):
        try:
            await client.delete_messages(e.chat_id, [e.id], revoke=False)
        except Exception:
            pass
        return

    # 3) حفظ الوسائط ذاتية التدمير
    if S["save_ttl"] and e.media and getattr(e.media, "ttl_seconds", None):
        try:
            os.makedirs("downloads", exist_ok=True)
            path = await e.download_media("downloads/")
            who = getattr(sender, "first_name", "") or ""
            await client.send_file("me", path, caption=f"💣 وسائط ذاتية التدمير من: {who} (`{sid}`)")
            os.remove(path)
        except Exception as ex:
            print("تعذر حفظ الوسائط:", ex)

    # 4) الرد التلقائي عند الغياب (مرة لكل شخص)
    if S["away"] and sid not in RUN["replied"]:
        RUN["replied"].add(sid)
        await e.reply(S["away_msg"])


# =====================================================
#                       أدوات
# =====================================================
@client.on(cmd(r"ترجمة(?: (\S+))?"))
async def translate(e):
    lang = e.pattern_match.group(1) or "ar"
    if not e.is_reply:
        return await e.edit("↩️ رد على الرسالة المراد ترجمتها\nمثال: `.ترجمة en`")
    r = await e.get_reply_message()
    text = r.raw_text
    if not text:
        return await e.edit("❌ لا يوجد نص للترجمة")
    try:
        from deep_translator import GoogleTranslator
    except ImportError:
        return await e.edit("❌ ثبّت المكتبة أولاً: `pip install deep-translator`")
    try:
        loop = asyncio.get_running_loop()
        res = await loop.run_in_executor(
            None, lambda: GoogleTranslator(source="auto", target=lang).translate(text)
        )
        await e.edit(f"🌐 **الترجمة ({lang}):**\n{res}")
    except Exception as ex:
        await e.edit(f"❌ فشلت الترجمة: {ex}")


@client.on(cmd(r"اذاعة (.+)"))
async def broadcast(e):
    text = e.pattern_match.group(1)
    await e.edit("📡 جاري الإذاعة للمجموعات...")
    ok = fail = 0
    async for d in client.iter_dialogs():
        if not d.is_group:
            continue
        try:
            await client.send_message(d.id, text)
            ok += 1
        except FloodWaitError as fw:
            await asyncio.sleep(fw.seconds + 1)
            fail += 1
        except Exception:
            fail += 1
        await asyncio.sleep(3)  # فاصل لتجنب القيود
    await e.edit(f"✅ انتهت الإذاعة\nنجح: {ok}\nفشل: {fail}")


@client.on(cmd(r"اسم (.+)"))
async def set_name(e):
    name = e.pattern_match.group(1).strip()[:64]
    try:
        await client(UpdateProfileRequest(first_name=name))
        await e.edit(f"✅ تم تغيير اسمك إلى: {name}")
    except Exception as ex:
        await e.edit(f"❌ تعذر تغيير الاسم: {ex}")


@client.on(cmd(r"نبذة (.+)"))
async def set_about(e):
    about = e.pattern_match.group(1).strip()[:70]
    try:
        await client(UpdateProfileRequest(about=about))
        await e.edit("✅ تم تغيير النبذة")
    except Exception as ex:
        await e.edit(f"❌ تعذر تغيير النبذة: {ex}")


@client.on(cmd(r"استعادة_الاسم"))
async def restore_name(e):
    o = S.get("orig")
    if not o:
        return await e.edit("❌ لا توجد بيانات أصلية محفوظة")
    try:
        await client(UpdateProfileRequest(first_name=o["first"], last_name=o["last"], about=o["about"]))
        await e.edit("✅ تمت استعادة الاسم والنبذة الأصليين")
    except Exception as ex:
        await e.edit(f"❌ تعذرت الاستعادة: {ex}")


# =====================================================
#                       تسلية
# =====================================================
async def send_dice(e, emoji):
    reply_to = e.reply_to_msg_id
    await e.delete()
    await client.send_file(e.chat_id, types.InputMediaDice(emoji), reply_to=reply_to)


@client.on(cmd(r"نرد"))
async def dice_cmd(e):
    await send_dice(e, "🎲")


@client.on(cmd(r"سهم"))
async def dart_cmd(e):
    await send_dice(e, "🎯")


@client.on(cmd(r"سلة"))
async def basket_cmd(e):
    await send_dice(e, "🏀")


@client.on(cmd(r"كرة"))
async def football_cmd(e):
    await send_dice(e, "⚽")


@client.on(cmd(r"بولينج"))
async def bowling_cmd(e):
    await send_dice(e, "🎳")


@client.on(cmd(r"سلوت"))
async def slot_cmd(e):
    await send_dice(e, "🎰")


@client.on(cmd(r"كتابة (.+)"))
async def typing_cmd(e):
    text = e.pattern_match.group(1)[:50]
    out = ""
    for ch in text:
        out += ch
        try:
            await e.edit(out + "▌")
        except Exception:
            pass
        await asyncio.sleep(0.3)
    try:
        await e.edit(out)
    except Exception:
        pass


@client.on(cmd(r"قلوب"))
async def hearts_cmd(e):
    for h in ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "❤️"]:
        try:
            await e.edit(h)
        except Exception:
            pass
        await asyncio.sleep(0.6)


@client.on(cmd(r"حب"))
async def love_cmd(e):
    if not e.is_reply:
        return await e.edit("↩️ رد على رسالة الشخص")
    r = await e.get_reply_message()
    s = await r.get_sender()
    name = getattr(s, "first_name", "") or "هذا الشخص"
    await e.edit(f"💘 نسبة الحب بينك وبين {name}: **{random.randint(0, 100)}%**")


@client.on(cmd(r"تكرار (\d+) (.+)"))
async def repeat_cmd(e):
    n = min(int(e.pattern_match.group(1)), 10)
    text = e.pattern_match.group(2)
    await e.delete()
    for _ in range(n):
        await client.send_message(e.chat_id, text)
        await asyncio.sleep(0.7)


@client.on(cmd(r"عكس (.+)"))
async def reverse_cmd(e):
    await e.edit(e.pattern_match.group(1)[::-1])


@client.on(cmd(r"تقليد"))
async def parrot_on(e):
    uid = await target_user(e)
    if uid is None or uid == RUN["owner"]:
        return await e.edit("↩️ رد على رسالة الشخص المراد تقليد كلامه")
    RUN["parrot"].add((e.chat_id, uid))
    await e.edit(f"🦜 سأكرر كلام `{uid}` في هذه الدردشة\nللإيقاف: `.ايقاف_تقليد`")


@client.on(cmd(r"ايقاف_تقليد"))
async def parrot_off(e):
    RUN["parrot"] = {p for p in RUN["parrot"] if p[0] != e.chat_id}
    await e.edit("✅ تم إيقاف التقليد في هذه الدردشة")


@client.on(events.NewMessage(incoming=True))
async def parrot_echo(e):
    if (e.chat_id, e.sender_id) in RUN["parrot"]:
        try:
            await client.send_message(e.chat_id, e.message)
            await asyncio.sleep(1)
        except Exception:
            pass


# =====================================================
#                  البوت المساعد (لوحة تحكم)
# =====================================================
def panel():
    return [
        [Button.inline("🏓 فحص", b"ping"), Button.inline("📊 إحصائيات", b"stats")],
        [Button.inline(f"🌙 الغياب: {onoff(S['away'])}", b"away")],
        [Button.inline(f"🔕 كتم الخاص: {onoff(S['block_private'])}", b"block")],
        [Button.inline(f"💣 حفظ الذاتي: {onoff(S['save_ttl'])}", b"ttl")],
        [Button.inline(f"👥 المكتومون: {len(S['muted'])}", b"muted")],
    ]


PANEL_TEXT = "⚙️ **لوحة تحكم السورس**\nللأوامر اكتب `.الاوامر` من حسابك"


@bot.on(events.NewMessage(pattern=r"^/start$", func=lambda e: e.is_private))
async def bot_start(e):
    if e.sender_id != RUN["owner"]:
        return await e.reply("هذا البوت خاص بالمالك فقط 🔒")
    await e.reply(PANEL_TEXT, buttons=panel())


@bot.on(events.CallbackQuery)
async def bot_cb(e):
    if e.sender_id != RUN["owner"]:
        return await e.answer("غير مسموح", alert=True)
    d = e.data
    if d == b"ping":
        return await e.answer(f"البنج شغال ✅ | {uptime()}", alert=True)
    if d == b"stats":
        u, g, c = await get_stats()
        return await e.answer(f"👤 خاص: {u}\n👥 مجموعات: {g}\n📢 قنوات: {c}", alert=True)
    if d == b"muted":
        return await e.answer(f"عدد المكتومين: {len(S['muted'])}", alert=True)
    if d == b"away":
        S["away"] = not S["away"]
        RUN["replied"].clear()
    elif d == b"block":
        S["block_private"] = not S["block_private"]
    elif d == b"ttl":
        S["save_ttl"] = not S["save_ttl"]
    save()
    await e.edit(PANEL_TEXT, buttons=panel())


# =====================================================
#                  نظام الإضافات (plugins)
# =====================================================
def load_plugins():
    for f in sorted(glob.glob(os.path.join("plugins", "*.py"))):
        name = os.path.basename(f)[:-3]
        try:
            spec = importlib.util.spec_from_file_location(name, f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.setup(client, bot, S, cmd)
            print("✅ تم تحميل إضافة:", name)
        except Exception as ex:
            print("❌ خطأ في إضافة", name, ":", ex)


# =====================================================
#                       التشغيل
# =====================================================
async def save_original_profile(me):
    if S.get("orig"):
        return
    about = ""
    try:
        full = await client(GetFullUserRequest("me"))
        about = full.full_user.about or ""
    except Exception:
        pass
    S["orig"] = {"first": me.first_name or "", "last": me.last_name or "", "about": about}
    save()


async def main():
    load()
    await client.start()
    me = await client.get_me()
    RUN["owner"] = me.id
    await save_original_profile(me)

    tasks = []
    if BOT_TOKEN:
        await bot.start(bot_token=BOT_TOKEN)
        tasks.append(bot.run_until_disconnected())
    else:
        print("⚠️ لم يتم وضع BOT_TOKEN، لن تعمل لوحة التحكم")

    load_plugins()
    print("✅ السورس يعمل، اكتب .الاوامر من حسابك")
    tasks.append(client.run_until_disconnected())
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
