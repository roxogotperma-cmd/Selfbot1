"""
Single-file Telegram Userbot.
Configure environment variables as documented in README.
Only owner-operated, non-spam features are included.
"""
import asyncio, logging, os, random, shlex, sys, sqlite3, json
import aiohttp
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError, RPCError
from telethon.tl.functions.account import UpdateProfileRequest, UpdateUsernameRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.types import ReactionEmoji, ChatBannedRights
from cryptography.fernet import Fernet, InvalidToken
from telethon import TelegramClient as BackupTelegramClient
from telethon.sessions import StringSession as BackupStringSession
import io

API_ID=int(os.getenv("TG_API_ID","0")); API_HASH=os.getenv("TG_API_HASH","")
SESSION=os.getenv("TG_SESSION_STRING",""); OWNER_ID=int(os.getenv("OWNER_ID","0"))
PREFIX=os.getenv("PREFIX",".."); TRANSLATE_KEY=os.getenv("GOOGLE_TRANSLATE_API_KEY","")
DB_PATH=os.getenv("DB_PATH","userbot.sqlite3")
BACKUP_BOT_TOKEN=os.getenv("BACKUP_BOT_TOKEN","")
BACKUP_CHANNEL_ID=os.getenv("BACKUP_CHANNEL_ID","")
BACKUP_ENCRYPTION_KEY=os.getenv("BACKUP_ENCRYPTION_KEY","")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log=logging.getLogger("userbot")
if not all([API_ID,API_HASH,SESSION,OWNER_ID]): raise SystemExit("Set TG_API_ID, TG_API_HASH, TG_SESSION_STRING, OWNER_ID.")

con=sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
con.execute("PRAGMA journal_mode=WAL")
con.execute("CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT NOT NULL)")
con.commit()
def get(k,d=None):
    row=con.execute("SELECT v FROM settings WHERE k=?",(k,)).fetchone()
    if not row: return d
    try: return json.loads(row[0])
    except: return row[0]
def put(k,v):
    con.execute("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",(k,json.dumps(v)))
    con.commit()
def delete(k):
    con.execute("DELETE FROM settings WHERE k=?",(k,)); con.commit()

client=TelegramClient(StringSession(SESSION),API_ID,API_HASH)
HELP="""**USERBOT MENU**
`..name <text>` `..bio <text>` `..username <text>` `..profile` `..restore`
`..afk [reason]` `..unafk` `..afkstatus` `..autoreply <text>` `..replyoff`
`..id` `..info` `..pin` `..unpin` `..dlt <count>` `..purge` (reply cutoff)
`..rxn on/off/😂`
`..ginfo` `..admins` `..ban` `..unban` `..mute` `..unmute`
`..coin` `..dice` `..quote` `..choose <a> <b>`
`..tr <language>` (reply to text)
`..ping` `..alive` `..restart` `..menu`
"""
quotes=["Great things are done by a series of small things brought together.","Stay curious. Keep learning.","Discipline beats motivation when motivation fades."]
http=None
LANG_CODES={"english":"en","hindi":"hi","spanish":"es","french":"fr","german":"de","japanese":"ja","korean":"ko","chinese":"zh-CN","arabic":"ar","russian":"ru","portuguese":"pt","italian":"it","bengali":"bn","urdu":"ur","punjabi":"pa","tamil":"ta","telugu":"te","marathi":"mr","gujarati":"gu","dutch":"nl","turkish":"tr","thai":"th","vietnamese":"vi","indonesian":"id","persian":"fa"}
async def tr(text,target):
    global http
    if not TRANSLATE_KEY: raise RuntimeError("Set GOOGLE_TRANSLATE_API_KEY.")
    if http is None or http.closed: http=aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25))
    target=LANG_CODES.get(target.casefold(),target)
    async with http.post("https://translation.googleapis.com/language/translate/v2",
        params={"key":TRANSLATE_KEY},data={"q":text,"target":target,"format":"text"}) as r:
        data=await r.json()
        if r.status!=200: raise RuntimeError(data.get("error",{}).get("message","Translation failed"))
        return data["data"]["translations"][0]["translatedText"]

@client.on(events.NewMessage(outgoing=True))
async def commands(e):
    if not e.raw_text or not e.raw_text.startswith(PREFIX): return
    me=await e.get_sender()
    if not me or me.id!=OWNER_ID: return
    try: p=shlex.split(e.raw_text[len(PREFIX):].strip())
    except ValueError: return
    if not p: return
    c=p[0].lower(); a=p[1:]; s=" ".join(a); rep=await e.get_reply_message()
    try:
        if c=="menu":
            await e.delete(); await e.respond(HELP)
        elif c in ("help","alive","ping"):
            await e.reply(HELP if c=="help" else ("Pong!" if c=="ping" else "*Userbot online*"),parse_mode="md")
        elif c=="name":
            await client(UpdateProfileRequest(first_name=s[:64])); await e.reply("*Name updated*",parse_mode="md")
        elif c=="bio":
            await client(UpdateProfileRequest(about=s[:70])); await e.reply("*Bio updated*",parse_mode="md")
        elif c=="username":
            await client(UpdateUsernameRequest(username=s.lstrip("@"))); await e.reply("*Username updated*",parse_mode="md")
        elif c=="profile":
            await e.reply(f"{me.first_name or ''} {me.last_name or ''}\\n@{me.username or 'none'}\\n`{me.id}`",parse_mode="md")
        elif c=="restore":
            snap=get("original_profile")
            if not snap:
                snap={"first_name":me.first_name or "","last_name":me.last_name or ""}
                put("original_profile",snap); await e.reply("Saved current name as restore point.")
            else:
                await client(UpdateProfileRequest(first_name=snap["first_name"],last_name=snap["last_name"],about=snap.get("about","")))
                await e.reply("*Original name restored*",parse_mode="md")
        elif c=="afk":
            put("afk",{"enabled":True,"reason":s or "Away"}); await e.reply("*AFK enabled*",parse_mode="md")
        elif c=="unafk":
            put("afk",{"enabled":False}); await e.reply("*AFK disabled*",parse_mode="md")
        elif c=="afkstatus":
            await e.reply("AFK: "+("on" if get("afk",{}).get("enabled") else "off"))
        elif c=="autoreply":
            put("autoreply",s); await e.reply("*Auto-reply saved*",parse_mode="md")
        elif c=="replyoff":
            delete("autoreply"); await e.reply("*Auto-reply disabled*",parse_mode="md")
        elif c=="id":
            await e.reply(f"Chat: `{e.chat_id}` | User: `{me.id}`",parse_mode="md")
        elif c=="info":
            u=await rep.get_sender() if rep else me
            await e.reply(f"{u.first_name or ''} @{u.username or 'none'}\\n`{u.id}`",parse_mode="md")
        elif c in ("pin","unpin"):
            if c=="pin" and not rep: return await e.reply("Reply to a message.")
            await (client.pin_message(e.chat_id,rep.id) if c=="pin" else client.unpin_message(e.chat_id,rep.id if rep else None))
            await e.reply(f"*Message {'pinned' if c=='pin' else 'unpinned'}*",parse_mode="md")
        elif c=="dlt":
            if not a or not a[0].isdigit(): return await e.reply("Usage: `..dlt <count>` (your own messages only)",parse_mode="md")
            ids=[]
            async for m in client.iter_messages(e.chat_id,limit=min(int(a[0]),1000)+1):
                if m.out: ids.append(m.id)
            if e.id not in ids: ids.append(e.id)
            for i in range(0,len(ids),100): await client.delete_messages(e.chat_id,ids[i:i+100],revoke=True)
            await e.respond(f"*Deleted {len(ids)} own messages*",parse_mode="md")
        elif c=="purge":
            if not rep: return await e.reply("Reply to cutoff message.")
            ids=[]
            async for m in client.iter_messages(e.chat_id,min_id=rep.id-1,limit=1000):
                if m.out: ids.append(m.id)
            if e.id not in ids: ids.append(e.id)
            for i in range(0,len(ids),100): await client.delete_messages(e.chat_id,ids[i:i+100],revoke=True)
            await e.respond(f"*Purged {len(ids)} own messages*",parse_mode="md")
        elif c=="rxn":
            if not a: return await e.reply("Use `..rxn on/off/😂`",parse_mode="md")
            if a[0]=="on": put("rxn_enabled",True); await e.reply("*Auto-reactions on*",parse_mode="md")
            elif a[0]=="off": put("rxn_enabled",False); await e.reply("*Auto-reactions off*",parse_mode="md")
            else: put("rxn_emoji",a[0]); await e.reply(f"*Reaction set: {a[0]}*",parse_mode="md")
        elif c=="ginfo":
            ch=await e.get_chat(); await e.reply(f"{getattr(ch,'title','Chat')}\\n`{e.chat_id}`",parse_mode="md")
        elif c=="admins":
            admins=[]
            async for u in client.iter_participants(e.chat_id,filter=__import__("telethon").functions.ChannelParticipantsAdmins):
                admins.append(f"{u.first_name or u.id} (`{u.id}`)")
            await e.reply("\\n".join(admins[:50]) or "No admins found.")
        elif c in ("ban","unban","mute","unmute"):
            if not rep: return await e.reply("Reply to a user.")
            u=await rep.get_sender()
            if c in ("ban","unban"): rights=ChatBannedRights(until_date=None,view_messages=(c=="ban"))
            else: rights=ChatBannedRights(until_date=None,send_messages=(c=="mute"),send_media=(c=="mute"),send_stickers=(c=="mute"),send_gifs=(c=="mute"))
            await client(EditBannedRequest(e.chat_id,u,rights))
            await e.reply(f"*User {c}d*" if c in ("ban","unban") else f"*User {'muted' if c=='mute' else 'unmuted'}*",parse_mode="md")
        elif c=="coin": await e.reply(random.choice(["Heads","Tails"]))
        elif c=="dice": await e.reply("🎲 "+str(random.randint(1,6)))
        elif c=="quote": await e.reply(random.choice(quotes))
        elif c=="choose": await e.reply(random.choice(a) if len(a)>1 else "Usage: `..choose option1 option2`",parse_mode="md")
        elif c=="tr":
            if not a or not rep or not rep.raw_text: return await e.reply("Reply to a text and use `..tr <language>`",parse_mode="md")
            await e.reply(await tr(rep.raw_text,a[0]))
        elif c=="restart":
            await e.reply("*Restarting…*",parse_mode="md"); os.execv(sys.executable,[sys.executable]+sys.argv)
        else:
            await e.reply("Unknown command. Use `..menu`.",parse_mode="md")
    except FloodWaitError as x:
        await e.reply(f"Telegram rate limit: wait {x.seconds}s.")
    except Exception as x:
        logging.exception("Command failed")
        await e.reply(f"Error: {type(x).__name__}: {str(x)[:180]}")

@client.on(events.NewMessage(incoming=True,func=lambda e:e.is_private))
async def incoming(e):
    try:
        state=get("afk",{"enabled":False})
        auto=get("autoreply")
        if state.get("enabled") or auto:
            key=f"afk_sent_{e.sender_id}"
            if not get(key,False):
                await e.reply(auto or f"I'm AFK. {state.get('reason','')}")
                put(key,True)
        if get("rxn_enabled",False):
            peer=await client.get_input_entity(e.chat_id)
            await client(SendReactionRequest(peer=peer,msg_id=e.id,
                reaction=[ReactionEmoji(emoticon=get("rxn_emoji","👍"))]))
    except Exception:
        logging.exception("Incoming handler failed")

async def channel_backup(bot_client, restore=False):
    if not (BACKUP_BOT_TOKEN and BACKUP_CHANNEL_ID and BACKUP_ENCRYPTION_KEY):
        return
    if restore:
        async for post in bot_client.iter_messages(BACKUP_CHANNEL_ID,limit=50):
            if post.file and (post.file.name or "").endswith(".enc"):
                encrypted=await bot_client.download_media(post,file=bytes)
                plain=Fernet(BACKUP_ENCRYPTION_KEY.encode()).decrypt(encrypted)
                temp=DB_PATH+".restore"
                with open(temp,"wb") as f: f.write(plain)
                global con
                con.close()
                os.replace(temp,DB_PATH)
                con=sqlite3.connect(DB_PATH,timeout=30,check_same_thread=False)
                con.execute("PRAGMA journal_mode=WAL")
                return
    else:
        con.execute("PRAGMA wal_checkpoint(FULL)"); con.commit()
        with open(DB_PATH,"rb") as f: encrypted=Fernet(BACKUP_ENCRYPTION_KEY.encode()).encrypt(f.read())
        await bot_client.send_file(BACKUP_CHANNEL_ID,io.BytesIO(encrypted),file_name="userbot-db.enc",caption="Encrypted database backup")

async def run():
    await client.start()
    me=await client.get_me()
    if me.id!=OWNER_ID: raise SystemExit("OWNER_ID does not match the authenticated account.")
    logging.info("Userbot ready: %s (%s)",me.username,me.id)
    if get("original_profile") is None:
        full=await client(GetFullUserRequest(me))
        put("original_profile",{"first_name":me.first_name or "","last_name":me.last_name or "","about":getattr(full.full_user,"about","") or ""})
    backup_client=None
    if BACKUP_BOT_TOKEN and BACKUP_CHANNEL_ID and BACKUP_ENCRYPTION_KEY:
        backup_client=BackupTelegramClient(BackupStringSession(),API_ID,API_HASH)
        await backup_client.start(bot_token=BACKUP_BOT_TOKEN)
        try: await channel_backup(backup_client,restore=True)
        except Exception: logging.exception("Could not restore latest channel backup")
        try: await channel_backup(backup_client,restore=False)
        except Exception: logging.exception("Initial channel backup failed")
    async def backups():
        while True:
            await asyncio.sleep(900)
            if backup_client:
                try: await channel_backup(backup_client,restore=False)
                except Exception: logging.exception("Channel backup failed")
    task=asyncio.create_task(backups())
    try:
        await client.run_until_disconnected()
    finally:
        task.cancel()
        if backup_client:
            try: await channel_backup(backup_client,restore=False)
            finally: await backup_client.disconnect()
        if http and not http.closed: await http.close()

if __name__=="__main__":
    asyncio.run(run())
