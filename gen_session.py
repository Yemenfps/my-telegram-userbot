"""شغّل هذا الملف على جهازك أنت (أو Termux) لتوليد STRING_SESSION.
pip install telethon && python gen_session.py"""
from telethon.sync import TelegramClient
from telethon.sessions import StringSession

api_id = int(input("API_ID: "))
api_hash = input("API_HASH: ")
with TelegramClient(StringSession(), api_id, api_hash) as c:
    print("\n=== STRING_SESSION (سرّية! لا تشاركها) ===\n")
    print(c.session.save())
