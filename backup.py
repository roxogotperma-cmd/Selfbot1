import io
import os
import logging
from cryptography.fernet import Fernet, InvalidToken
from telethon import TelegramClient
from telethon.sessions import StringSession

log = logging.getLogger(__name__)

class ChannelBackup:
    """Encrypted SQLite backup in a private channel, accessed by a dedicated backup bot."""
    def __init__(self, api_id, api_hash, bot_token, channel_id, key, db_path):
        self.api_id, self.api_hash = api_id, api_hash
        self.bot_token, self.channel_id = bot_token, channel_id
        self.key, self.db_path = key, db_path
        self.client = None

    def ready(self):
        return bool(self.bot_token and self.channel_id and self.key)

    async def connect(self):
        if not self.ready():
            return False
        if self.client is None:
            self.client = TelegramClient(StringSession(), self.api_id, self.api_hash)
            await self.client.start(bot_token=self.bot_token)
        return True

    async def upload(self):
        if not self.ready() or not os.path.exists(self.db_path):
            return
        await self.connect()
        import sqlite3
        checkpoint = sqlite3.connect(self.db_path, timeout=30)
        try:
            checkpoint.execute("PRAGMA wal_checkpoint(FULL)")
        finally:
            checkpoint.close()
        fernet = Fernet(self.key.encode())
        with open(self.db_path, "rb") as f:
            encrypted = fernet.encrypt(f.read())
        await self.client.send_file(
            self.channel_id, io.BytesIO(encrypted),
            file_name="userbot-db.enc", caption="Encrypted userbot database backup"
        )

    async def restore_latest(self):
        if not self.ready():
            log.info("Channel backup not configured; using local database.")
            return
        await self.connect()
        async for msg in self.client.iter_messages(self.channel_id, limit=50):
            if msg.file and (msg.file.name or "").endswith(".enc"):
                encrypted = await self.client.download_media(msg, file=bytes)
                try:
                    plain = Fernet(self.key.encode()).decrypt(encrypted)
                except (InvalidToken, ValueError) as e:
                    raise RuntimeError("Latest backup cannot be decrypted; check BACKUP_ENCRYPTION_KEY.") from e
                temp = self.db_path + ".restore"
                with open(temp, "wb") as f:
                    f.write(plain)
                os.replace(temp, self.db_path)
                log.info("Restored latest encrypted database backup from Telegram channel.")
                return
        log.warning("No encrypted database backup found in backup channel; keeping local database.")

    async def close(self):
        if self.client:
            await self.client.disconnect()
