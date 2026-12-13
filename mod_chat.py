from telethon.errors import FloodWaitError

async def handle(client, event, cmd, args):
    replied = await event.get_reply_message()
    if cmd == "id":
        sender = await event.get_sender()
        await event.reply(f"Chat ID: `{event.chat_id}`\nYour ID: `{sender.id if sender else 'unknown'}`", parse_mode="md")
    elif cmd == "info":
        target = await replied.get_sender() if replied else await event.get_sender()
        if not target: return await event.reply("No user information available.")
        name = " ".join(x for x in [getattr(target,"first_name",None), getattr(target,"last_name",None)] if x)
        await event.reply(f"Name: {name or 'Unknown'}\nUsername: @{getattr(target,'username',None) or 'none'}\nID: `{target.id}`", parse_mode="md")
    elif cmd == "pin":
        if not replied: return await event.reply("Reply to a message to pin it.")
        await client.pin_message(event.chat_id, replied.id)
        await event.reply("*Message pinned*", parse_mode="md")
    elif cmd == "unpin":
        if replied:
            await client.unpin_message(event.chat_id, replied.id)
        else:
            await client.unpin_message(event.chat_id)
        await event.reply("*Message unpinned*", parse_mode="md")
    elif cmd == "dlt":
        if not args or not args[0].isdigit():
            return await event.reply("Usage: `..dlt <number>` (deletes only your own recent messages)", parse_mode="md")
        count = min(int(args[0]), 1000)
        ids = []
        async for msg in client.iter_messages(event.chat_id, limit=count + 1):
            if msg.out:
                ids.append(msg.id)
        if event.id not in ids:
            ids.append(event.id)
        for start in range(0, len(ids), 100):
            await client.delete_messages(event.chat_id, ids[start:start+100], revoke=True)
        await event.respond(f"*Deleted {len(ids)} of your messages*", parse_mode="md")
    elif cmd == "purge":
        if not replied:
            return await event.reply("Reply to the cutoff message, then use `..purge`.")
        ids = []
        async for msg in client.iter_messages(event.chat_id, min_id=replied.id - 1, limit=1000):
            if msg.out:
                ids.append(msg.id)
        if event.id not in ids: ids.append(event.id)
        for start in range(0, len(ids), 100):
            await client.delete_messages(event.chat_id, ids[start:start+100], revoke=True)
        await event.respond(f"*Purged {len(ids)} of your messages*", parse_mode="md")
