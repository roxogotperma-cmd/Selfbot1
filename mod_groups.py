from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.types import ChatBannedRights

async def handle(client, event, cmd, args):
    replied = await event.get_reply_message()
    if cmd == "ginfo":
        chat = await event.get_chat()
        await event.reply(f"Title: {getattr(chat,'title','Private chat')}\nID: `{event.chat_id}`", parse_mode="md")
    elif cmd == "admins":
        from telethon.tl.types import ChannelParticipantsAdmins
        admins = []
        async for user in client.iter_participants(event.chat_id, filter=ChannelParticipantsAdmins):
            admins.append(f"• {user.first_name or user.id} (`{user.id}`)")
        await event.reply("\n".join(admins[:50]) or "No admins found.")
    elif cmd in ("ban", "unban", "mute", "unmute"):
        if not replied:
            return await event.reply("Reply to the user's message first.")
        user = await replied.get_sender()
        if cmd in ("ban", "unban"):
            rights = ChatBannedRights(until_date=None, view_messages=(cmd == "ban"))
        else:
            rights = ChatBannedRights(until_date=None,
                send_messages=(cmd == "mute"), send_media=(cmd == "mute"),
                send_stickers=(cmd == "mute"), send_gifs=(cmd == "mute"))
        await client(EditBannedRequest(event.chat_id, user, rights))
        await event.reply(f"*User {'banned' if cmd == 'ban' else 'unbanned' if cmd == 'unban' else 'muted' if cmd == 'mute' else 'unmuted'}*", parse_mode="md")
