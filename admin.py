from core import client, cmd


async def _target(e):
    r = await e.get_reply_message()
    if not r:
        await e.edit("↩️ رد على رسالة العضو أولاً")
        return None
    return r


@cmd("حظر", "حظر العضو (بالرد)", "المجموعات")
async def ban(e):
    r = await _target(e)
    if not r:
        return
    try:
        await client.edit_permissions(e.chat_id, r.sender_id, view_messages=False)
        await e.edit("🚫 تم الحظر")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@cmd("رفع_الحظر", "فك الحظر (بالرد)", "المجموعات")
async def unban(e):
    r = await _target(e)
    if not r:
        return
    try:
        await client.edit_permissions(e.chat_id, r.sender_id, view_messages=True)
        await e.edit("✅ تم فك الحظر")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@cmd("طرد", "طرد العضو (بالرد)", "المجموعات")
async def kick(e):
    r = await _target(e)
    if not r:
        return
    try:
        await client.kick_participant(e.chat_id, r.sender_id)
        await e.edit("👢 تم الطرد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@cmd("كتم", "كتم العضو (بالرد)", "المجموعات")
async def mute(e):
    r = await _target(e)
    if not r:
        return
    try:
        await client.edit_permissions(e.chat_id, r.sender_id, send_messages=False)
        await e.edit("🔇 تم الكتم")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@cmd("فك_الكتم", "فك الكتم (بالرد)", "المجموعات")
async def unmute(e):
    r = await _target(e)
    if not r:
        return
    try:
        await client.edit_permissions(e.chat_id, r.sender_id, send_messages=True)
        await e.edit("🔊 تم فك الكتم")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@cmd("تثبيت", "تثبيت الرسالة (بالرد)", "المجموعات")
async def pin(e):
    r = await _target(e)
    if not r:
        return
    try:
        await client.pin_message(e.chat_id, r.id)
        await e.edit("📌 تم التثبيت")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@cmd("مسح", "حذف كل الرسائل من الرسالة المردود عليها", "المجموعات")
async def purge(e):
    r = await _target(e)
    if not r:
        return
    ids = [m.id async for m in client.iter_messages(e.chat_id, min_id=r.id - 1)]
    await client.delete_messages(e.chat_id, ids)


@cmd("حذف", "حذف الرسالة المردود عليها", "المجموعات")
async def delete(e):
    r = await e.get_reply_message()
    if r:
        await r.delete()
    await e.delete()
