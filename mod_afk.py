async def handle(client, db, event, cmd, text):
    if cmd == "afk":
        db.set("afk", {"enabled": True, "reason": text or "Away"})
        await event.reply("*AFK enabled*", parse_mode="md")
    elif cmd == "unafk":
        db.set("afk", {"enabled": False, "reason": ""})
        await event.reply("*AFK disabled*", parse_mode="md")
    elif cmd == "afkstatus":
        state = db.get("afk", {"enabled": False})
        await event.reply(f"AFK: {'on' if state.get('enabled') else 'off'}")
    elif cmd == "autoreply":
        if not text: return await event.reply("Usage: `..autoreply <text>`", parse_mode="md")
        db.set("autoreply", text)
        await event.reply("*Auto-reply saved*", parse_mode="md")
    elif cmd == "replyoff":
        db.delete("autoreply")
        await event.reply("*Auto-reply disabled*", parse_mode="md")

async def incoming(client, db, event):
    if not event.is_private:
        return
    me = await client.get_me()
    if event.sender_id == me.id:
        return
    state = db.get("afk", {"enabled": False})
    reply = db.get("autoreply")
    if state.get("enabled") or reply:
        key = f"afk_notice_{event.sender_id}"
        if db.get(key, False):
            return
        text = reply or f"I'm currently AFK. {state.get('reason','')}"
        try:
            await event.reply(text)
            db.set(key, True)
        except Exception:
            pass
