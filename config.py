import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class Config:
    API_ID = int(os.getenv("API_ID", "0"))
    API_HASH = os.getenv("API_HASH", "")
    SESSION = os.getenv("STRING_SESSION", "")
    BOT_TOKEN = os.getenv("BOT_TOKEN", "")
    PREFIX = os.getenv("PREFIX", "+")
    PORT = int(os.getenv("PORT", "8080"))
