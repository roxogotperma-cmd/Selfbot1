import random

QUOTES = [
    "Great things are done by a series of small things brought together.",
    "Stay curious. Keep learning.",
    "Discipline beats motivation when motivation fades."
]

async def handle(event, cmd, args):
    if cmd == "coin":
        result = random.choice(["Heads", "Tails"])
    elif cmd == "dice":
        result = f"🎲 {random.randint(1, 6)}"
    elif cmd == "quote":
        result = random.choice(QUOTES)
    else:
        if len(args) < 2:
            return await event.reply("Usage: `..choose option1 option2 ...`", parse_mode="md")
        result = random.choice(args)
    await event.reply(result)
