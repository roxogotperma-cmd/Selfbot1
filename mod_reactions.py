from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.types import ReactionEmoji

async def handle(client, db, event, cmd, args):
    if cmd == "autoreact":
        cmd, args = "rxn", ["on"]
    elif cmd == "reactoff":
        cmd, args = "rxn", ["off"]
    if not args:
        return await event.reply("Usage: `..rxn on`, `..rxn off`, or `..rxn 😂`", parse_mode="md")
    value = args[0]
    if value == "on":
        db.set("rxn_enabled", True)
        await event.reply("*Auto-reactions enabled*", parse_mode="md")
    elif value == "off":
        db.set("rxn_enabled", False)
        await event.reply("*Auto-reactions disabled*", parse_mode="md")
    else:
        db.set("rxn_emoji", value)
        await event.reply(f"*Reaction set to {value}*", parse_mode="md")

async def incoming(client, db, event):
    if not db.get("rxn_enabled", False) or event.out:
        return
    emoji = db.get("rxn_emoji", "👍")
    try:
        peer = await client.get_input_entity(event.chat_id)
        await client(SendReactionRequest(peer=peer, msg_id=event.id,
                                         reaction=[ReactionEmoji(emoticon=emoji)]))
    except Exception:
        pass
