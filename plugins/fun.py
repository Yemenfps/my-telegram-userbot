import asyncio
import json
import os
import random

from telethon import utils
from telethon.tl import functions, types
from telethon.tl.types import InputMediaDice

from core import client, cmd

DIR = "backup"
STATE = f"{DIR}/state.json"
os.makedirs(DIR, exist_ok=True)
TASK = {"t": None}


# ================= حفظ واسترجاع الحساب =================

def _load():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _save(d):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)


async def _revert():
    st = _load()
    if not st:
        return False
    await client(functions.account.UpdateProfileRequest(
        first_name=st["first"] or "—", last_name=st["last"], about=st["bio"]))
    ids = set(st.get("photo_ids", []))
    if ids:
        photos = await client.get_profile_photos("me")
        todel = [utils.get_input_photo(p) for p in photos if p.id in ids]
        if todel:
            await client(functions.photos.DeletePhotosRequest(id=todel))
    os.remove(STATE)
    return True


async def _auto_revert(minutes):
    await asyncio.sleep(minutes * 60)
    try:
        if await _revert():
            await client.send_message("me", "⏰ تمت إعادة حسابك تلقائياً بعد انتهاء مدة التقليد")
    except Exception as ex:
        await client.send_message("me", f"❌ فشلت الإعادة التلقائية: {ex}\nاستخدم +استرجاع")


@cmd("تقليد", "نسخ اسم وصورة ونبذة شخص (بالرد أو @يوزر)، وأضف دقائق للإعادة التلقائية: +تقليد @user 10", "تسلية")
async def clone(e):
    args = (e.pattern_match.group(1) or "").split()
    minutes = int(args.pop()) if args and args[-1].isdigit() and len(args) > 1 or (
        args and args[-1].isdigit() and e.is_reply) else None
    r = await e.get_reply_message()
    try:
        if args:
            a = args[0]
            user = await client.get_entity(int(a) if a.lstrip("-").isdigit() else a)
        elif r:
            user = await r.get_sender()
        else:
            return await e.edit("↩️ رد على رسالة الشخص أو اكتب: `+تقليد @user`")
    except Exception as ex:
        return await e.edit(f"❌ {ex}")
    if not isinstance(user, types.User):
        return await e.edit("❌ الهدف ليس مستخدماً")
    me = await client.get_me()
    if user.id == me.id:
        return await e.edit("😅 هذا حسابك أنت")

    await e.edit("⏳ جاري التقليد...")
    try:
        st = _load()
        if not st:  # نحفظ حسابك الأصلي مرة واحدة فقط
            full = await client(functions.users.GetFullUserRequest("me"))
            st = {"first": me.first_name or "", "last": me.last_name or "",
                  "bio": full.full_user.about or "", "photo_ids": []}
            _save(st)
            await client.send_message(
                "me", f"🔐 **نسخة احتياطية من حسابك**\nالاسم: {st['first']} {st['last']}\nالنبذة: {st['bio'] or '—'}")
            old = await client.download_profile_photo("me", file=f"{DIR}/orig.jpg")
            if old:
                await client.send_file("me", old, caption="🖼 صورتك الأصلية")

        tf = await client(functions.users.GetFullUserRequest(user.id))
        await client(functions.account.UpdateProfileRequest(
            first_name=user.first_name or "—", last_name=user.last_name or "",
            about=(tf.full_user.about or "")[:70]))

        photo_note = ""
        path = await client.download_profile_photo(user, file=f"{DIR}/target.jpg")
        if path:
            up = await client.upload_file(path)
            res = await client(functions.photos.UploadProfilePhotoRequest(file=up))
            st["photo_ids"].append(res.photo.id)
            _save(st)
        else:
            photo_note = " (بدون صورة، ربما مخفية أو غير موجودة)"
    except Exception as ex:
        return await e.edit(f"❌ فشل التقليد: {ex}")

    if TASK["t"]:
        TASK["t"].cancel()
    msg = f"🎭 تم تقليد **{user.first_name}**{photo_note}\nللإعادة: `+استرجاع`"
    if minutes:
        TASK["t"] = asyncio.create_task(_auto_revert(minutes))
        msg += f"\n⏰ إعادة تلقائية بعد {minutes} دقيقة"
    await e.edit(msg)


@cmd("استرجاع", "إعادة اسمك وصورتك ونبذتك الأصلية بعد التقليد", "تسلية")
async def revert(e):
    try:
        ok = await _revert()
    except Exception as ex:
        return await e.edit(f"❌ {ex}")
    if TASK["t"]:
        TASK["t"].cancel()
    await e.edit("✅ تمت إعادة حسابك" if ok else "ℹ️ لا يوجد تقليد فعّال لاسترجاعه")


# ================= ألعاب تيليجرام الأصلية =================

def _dice(name, emoji):
    @cmd(name, f"إرسال {emoji}", "تسلية")
    async def _h(e):
        await e.delete()
        await client.send_file(e.chat_id, InputMediaDice(emoji), reply_to=e.reply_to_msg_id)


for _n, _em in {"نرد": "🎲", "سهم": "🎯", "سلة": "🏀", "كرة": "⚽", "بولينج": "🎳", "حظ": "🎰"}.items():
    _dice(_n, _em)


# ================= تسلية نصية =================

@cmd("عملة", "رمي عملة: صورة أو كتابة", "تسلية")
async def coin(e):
    await e.edit(f"🪙 {random.choice(['صورة', 'كتابة'])}")


@cmd("اختر", "اختيار عشوائي: +اختر بيتزا | برجر | شاورما", "تسلية")
async def choose(e):
    raw = e.pattern_match.group(1) or ""
    opts = [o.strip() for o in raw.replace("،", "|").replace("\n", "|").split("|") if o.strip()]
    if len(opts) < 2:
        return await e.edit("اكتب خيارين على الأقل مفصولة بـ |")
    await e.edit(f"🎯 اخترت لك: **{random.choice(opts)}**")


@cmd("كتابة", "تأثير آلة كاتبة للنص", "تسلية")
async def typer(e):
    words = (e.pattern_match.group(1) or "").split()[:30]
    if not words:
        return await e.edit("اكتب النص بعد الأمر")
    out = ""
    for w in words:
        out += w + " "
        try:
            await e.edit(out + "▌")
        except Exception:
            pass
        await asyncio.sleep(0.5)
    await e.edit(out.strip())


@cmd("قلوب", "قلوب متحركة", "تسلية")
async def hearts(e):
    for h in ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "❤️"]:
        try:
            await e.edit(h * 3)
        except Exception:
            pass
        await asyncio.sleep(0.6)
