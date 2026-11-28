import asyncio
import importlib
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from config import Config
from core import client


class _Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Nova Userbot is running")

    def log_message(self, *a):
        pass


def keep_alive():
    """سيرفر بسيط لخدمات الاستضافة التي تتطلب منفذاً وتفحص الصحة."""
    HTTPServer(("0.0.0.0", Config.PORT), _Health).serve_forever()


def load_plugins():
    for f in sorted(Path("plugins").glob("*.py")):
        if f.stem.startswith("_"):
            continue
        importlib.import_module(f"plugins.{f.stem}")
        print(f"✔ plugin: {f.stem}")


async def main():
    await client.start()
    me = await client.get_me()
    load_plugins()
    if Config.BOT_TOKEN:
        from bot import start_bot
        await start_bot(me.id)
        print("✔ assistant bot started")
    print(f"🚀 Nova Userbot يعمل باسم: {me.first_name}")
    await client.run_until_disconnected()


if __name__ == "__main__":
    threading.Thread(target=keep_alive, daemon=True).start()
    asyncio.run(main())
