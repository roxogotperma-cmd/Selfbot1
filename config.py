import os

def env_int(name, default=0):
    value = os.getenv(name, str(default)).strip()
    return int(value) if value else default

API_ID = env_int("TG_API_ID")
API_HASH = os.getenv("TG_API_HASH", "")
SESSION_STRING = os.getenv("TG_SESSION_STRING", "")
OWNER_ID = env_int("OWNER_ID")
PREFIX = os.getenv("PREFIX", "..")
GOOGLE_TRANSLATE_API_KEY = os.getenv("GOOGLE_TRANSLATE_API_KEY", "")
BACKUP_BOT_TOKEN = os.getenv("BACKUP_BOT_TOKEN", "")
BACKUP_CHANNEL_ID = os.getenv("BACKUP_CHANNEL_ID", "")
BACKUP_ENCRYPTION_KEY = os.getenv("BACKUP_ENCRYPTION_KEY", "")
DB_PATH = os.getenv("DB_PATH", "userbot.sqlite3")
