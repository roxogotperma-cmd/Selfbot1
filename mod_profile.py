from telethon.tl.functions.account import UpdateProfileRequest, UpdateUsernameRequest

async def handle(client, db, event, cmd, text):
    me = await client.get_me()
    if cmd == "profile":
        await event.reply(f"**Name:** {me.first_name or ''} {me.last_name or ''}\n"
                          f"**Username:** @{me.username or 'none'}\n**ID:** `{me.id}`")
    elif cmd == "name":
        if not text: return await event.reply("Usage: `..name <new name>`", parse_mode="md")
        await client(UpdateProfileRequest(first_name=text[:64]))
        await event.reply("*Name updated*", parse_mode="md")
    elif cmd == "bio":
        await client(UpdateProfileRequest(about=text[:70]))
        await event.reply("*Bio updated*", parse_mode="md")
    elif cmd == "username":
        if not text: return await event.reply("Usage: `..username <username>`", parse_mode="md")
        await client(UpdateUsernameRequest(username=text.lstrip("@")))
        await event.reply("*Username updated*", parse_mode="md")
    elif cmd == "restore":
        snap = db.get("original_profile")
        if not snap:
            snap = {"first_name": me.first_name or "", "last_name": me.last_name or "",
                    "about": (await client.get_me()).about if hasattr(me, "about") else ""}
            db.set("original_profile", snap)
            return await event.reply("No saved original profile existed. Current name snapshot saved; set bio manually if needed.")
        await client(UpdateProfileRequest(first_name=snap.get("first_name",""),
                                          last_name=snap.get("last_name",""),
                                          about=snap.get("about","")))
        await event.reply("*Original profile restored*", parse_mode="md")
