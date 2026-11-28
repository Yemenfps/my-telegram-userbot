import re
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from config import Config

if not (Config.API_ID and Config.API_HASH and Config.SESSION):
    raise SystemExit("❌ تأكد من ضبط API_ID و API_HASH و STRING_SESSION")

client = TelegramClient(StringSession(Config.SESSION), Config.API_ID, Config.API_HASH)

# سجل الأوامر لقائمة المساعدة: {القسم: [(الأمر, الوصف)]}
HELP = {}


def cmd(pattern, help="", category="عام"):
    """ديكوريتر لتسجيل أمر يعمل فقط عند كتابتك أنت (outgoing)."""
    HELP.setdefault(category, []).append((pattern, help))
    regex = rf"^{re.escape(Config.PREFIX)}{pattern}(?:\s+([\s\S]+))?$"

    def deco(func):
        client.add_event_handler(func, events.NewMessage(outgoing=True, pattern=regex))
        return func

    return deco
