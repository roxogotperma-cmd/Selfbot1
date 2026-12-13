import asyncio
import logging
import os
import random
import shlex
import sys
from pathlib import Path

import aiohttp
from telethon import TelegramClient, events, functions, types
from telethon.errors import FloodWaitError, RPCError
from telethon.sessions import StringSession

from config import (
    API_ID, API_HASH, SESSION_STRING, OWNER_ID, PREFIX,
    GOOGLE_TRANSLATE_API_KEY, BACKUP_BOT_TOKEN, BACKUP_CHANNEL_ID,
    BACKUP_ENCRYPTION_KEY, DB_PATH
)
from database import Database
from backup import ChannelBackup
import mod_profile as profile
import mod_afk as afk
import mod_chat as chat
import mod_reactions as reactions
import mod_groups as groups
import mod_fun as fun

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("userbot")

if not API_ID or not API_HASH or not SESSION_STRING or not OWNER_ID:
    raise SystemExit("Set TG_API_ID, TG_API_HASH, TG_SESSION_STRING and OWNER_ID in environment.")

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
db = Database(DB_PATH)
backup = ChannelBackup(API_ID, API_HASH, BACKUP_BOT_TOKEN, BACKUP_CHANNEL_ID, BACKUP_ENCRYPTION_KEY, DB_PATH)
translate_session = None


async def safe_reply(event, text, **kwargs):
    try:
        return await event.reply(text, **kwargs)
    except FloodWaitError as e:
        await asyncio.sleep(min(e.seconds, 60))
        return await event.reply(text, **kwargs)
    except RPCError as e:
        log.warning("Telegram RPC error: %s", e)
        return None


def parse(text):
    try:
        parts = shlex.split(text[len(PREFIX):].strip())
        return (parts[0].lower(), parts[1:]) if parts else (None, [])
    except ValueError:
        return None, []


LANGUAGE_CODES = {
    "english":"en", "hindi":"hi", "spanish":"es", "french":"fr", "german":"de",
    "japanese":"ja", "korean":"ko", "chinese":"zh-CN", "arabic":"ar", "russian":"ru",
    "portuguese":"pt", "italian":"it", "bengali":"bn", "urdu":"ur", "punjabi":"pa",
    "tamil":"ta", "telugu":"te", "marathi":"mr", "gujarati":"gu", "dutch":"nl",
    "turkish":"tr", "thai":"th", "vietnamese":"vi", "indonesian":"id", "persian":"fa"
}

async def translate(text, target):
    global translate_session
    if not GOOGLE_TRANSLATE_API_KEY:
        raise RuntimeError("Translation is not configured. Add GOOGLE_TRANSLATE_API_KEY.")
    if translate_session is None or translate_session.closed:
        translate_session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25))
    target = LANGUAGE_CODES.get(target.casefold(), target)
    url = "https://translation.googleapis.com/language/translate/v2"
    async with translate_session.post(
        url, params={"key": GOOGLE_TRANSLATE_API_KEY},
        data={"q": text, "target": target, "format": "text"}
    ) as response:
        payload = await response.json()
        if response.status != 200:
            raise RuntimeError(payload.get("error", {}).get("message", "Translation API error"))
        return payload["data"]["translations"][0]["translatedText"]


async def command_handler(event):
    if not event.is_private and event.chat_id is None:
        return
    if not event.raw_text or not event.raw_text.startswith(PREFIX):
        return
    sender = await event.get_sender()
    if not sender or getattr(sender, "id", None) != OWNER_ID:
        return

    cmd, args = parse(event.raw_text)
    if not cmd:
        return
    argtext = " ".join(args)
    try:
        if cmd == "menu":
            await event.delete()
            await safe_reply(event, HELP)
        elif cmd in ("ping", "alive"):
            await safe_reply(event, "Pong!" if cmd == "ping" else "*Userbot online*", parse_mode="md")
        elif cmd == "help":
            await safe_reply(event, HELP)
        elif cmd in ("name", "bio", "username", "profile", "restore"):
            await profile.handle(client, db, event, cmd, argtext)
        elif cmd in ("afk", "unafk", "afkstatus", "autoreply", "replyoff"):
            await afk.handle(client, db, event, cmd, argtext)
        elif cmd in ("id", "info", "pin", "unpin", "purge", "dlt"):
            await chat.handle(client, event, cmd, args)
        elif cmd in ("rxn", "autoreact", "reactoff"):
            await reactions.handle(client, db, event, cmd, args)
        elif cmd in ("ginfo", "admins", "ban", "unban", "mute", "unmute"):
            await groups.handle(client, event, cmd, args)
        elif cmd in ("coin", "dice", "quote", "choose"):
            await fun.handle(event, cmd, args)
        elif cmd == "tr":
            if not args:
                await safe_reply(event, "Usage: `..tr <language>`", parse_mode="md")
                return
            replied = await event.get_reply_message()
            if not replied or not replied.raw_text:
                await safe_reply(event, "Reply to a text message first.")
                return
            result = await translate(replied.raw_text, args[0])
            await safe_reply(event, result)
        elif cmd in ("copy", "bdc", "rep", "repx", "st", "stp", "dltall"):
            await safe_reply(
                event,
                "This command is intentionally not enabled in this safe build. "
                "It involves identity copying, repeated/unsolicited messaging, or broad destructive actions."
            )
        elif cmd == "restart":
            await safe_reply(event, "*Restarting userbot…*", parse_mode="md")
            os.execv(sys.executable, [sys.executable] + sys.argv)
        else:
            await safe_reply(event, f"Unknown command: `{PREFIX}{cmd}`. Use `..menu`.", parse_mode="md")
    except FloodWaitError as e:
        await safe_reply(event, f"Telegram rate limit: wait {e.seconds} seconds.")
    except Exception as e:
        log.exception("Command failed: %s", cmd)
        await safe_reply(event, f"Command error: {type(e).__name__}: {str(e)[:250]}")


HELP = """**USERBOT COMMAND MENU**

**Profile**
`..name <text>` — change display name
`..bio <text>` — change bio
`..username <text>` — change username
`..profile` — show your profile
`..restore` — restore saved original profile snapshot

**AFK / Auto-reply**
`..afk [reason]` — enable AFK
`..unafk` — disable AFK
`..afkstatus` — show AFK status
`..autoreply <text>` — set AFK auto-reply
`..replyoff` — disable auto-reply

**Chat**
`..id` — show chat and sender IDs
`..info` — show replied user/chat information
`..pin` / `..unpin` — pin/unpin replied message
`..dlt <count>` — delete your own latest messages
`..purge` — delete your own messages up to replied message

**Reactions**
`..rxn 😂` — set reaction emoji
`..rxn on` — enable auto-reactions
`..rxn off` — disable auto-reactions

**Groups (admin permissions required)**
`..ginfo` — group information
`..admins` — list admins
`..ban` / `..unban` — moderate replied user
`..mute` / `..unmute` — restrict/unrestrict replied user

**Translation**
Reply to text and use `..tr <language>` (e.g. `..tr hindi`).

**Fun / Owner**
`..coin`, `..dice`, `..quote`, `..choose <a> <b>`
`..ping`, `..alive`, `..restart`, `..help`, `..menu`

Only your configured OWNER_ID can run commands.
Some requested high-volume, repeated, impersonation, and broad destructive commands are not enabled.
"""


async def main():
    await client.start()
    me = await client.get_me()
    if me.id != OWNER_ID:
        raise SystemExit(f"Configured OWNER_ID {OWNER_ID} does not match logged-in account {me.id}.")
    log.info("Userbot started as %s (%s)", getattr(me, "username", None), me.id)
    # Capture an initial restore point before profile changes are made.
    if db.get("original_profile") is None:
        from telethon.tl.functions.users import GetFullUserRequest
        full = await client(GetFullUserRequest(me))
        db.set("original_profile", {
            "first_name": me.first_name or "", "last_name": me.last_name or "",
            "about": getattr(full.full_user, "about", "") or ""
        })

    try:
        await backup.restore_latest()
    except Exception:
        log.exception("Database restore failed; continuing with local database.")
    try:
        await backup.upload()
    except Exception:
        log.exception("Initial database backup failed")

    client.add_event_handler(command_handler, events.NewMessage(outgoing=True))
    # AFK responder and auto-reactions run as independent event handlers.
    client.add_event_handler(lambda e: afk.incoming(client, db, e), events.NewMessage(incoming=True))
    client.add_event_handler(lambda e: reactions.incoming(client, db, e), events.NewMessage(incoming=True))

    async def periodic_backup():
        while True:
            await asyncio.sleep(900)
            try:
                await backup.upload()
            except Exception:
                log.exception("Scheduled database backup failed")

    backup_task = asyncio.create_task(periodic_backup())
    try:
        await client.run_until_disconnected()
    finally:
        backup_task.cancel()
        if translate_session and not translate_session.closed:
            await translate_session.close()
        try:
            await backup.upload()
        finally:
            await backup.close()


if __name__ == "__main__":
    asyncio.run(main())
