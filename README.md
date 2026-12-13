# Telegram Userbot (safe starter)

## Important scope
This starter implements personal account commands for one owner account. It does **not** implement multi-user session collection or DM session-string delivery. Never ask users to send session strings to a bot; a session string grants account access.

Repeated targeted messaging, unsolicited group-wide broadcasts, media flooding, profile impersonation, and broad destructive chat deletion are intentionally not included. `..mute` / `..unmute` are group moderation commands and require admin permissions. `..dlt` and `..purge` delete only your own messages.

## Files
- `main.py`: Telethon client and command router
- `modules/`: feature modules
- `texts.py`: placeholder for your own local text snippets (not used for automated spamming)
- `database.py`: SQLite settings store
- `backup.py`: encrypted database backup to a Telegram channel
- `.env.example`: configuration template

## Setup
1. Create a Telegram API application at https://my.telegram.org and obtain API ID / API hash.
2. Generate your own Telethon session string locally. Keep it secret.
3. Copy `.env.example` to `.env` and fill values.
4. Install dependencies: `pip install -r requirements.txt`
5. Run: `python main.py`

## Render
Create a **Background Worker** (not a Web Service), connect the repository, and use:
- Build command: `pip install -r requirements.txt`
- Start command: `python main.py`

Add the environment variables from `.env.example` in Render. Do not commit `.env`.

## Encrypted channel backup
Create a private Telegram channel and add a **dedicated backup bot** as an administrator/member with permission to post documents and read channel history. Set `BACKUP_BOT_TOKEN`, `BACKUP_CHANNEL_ID`, and `BACKUP_ENCRYPTION_KEY`. Generate a Fernet key locally:
`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`

At startup the app checks the latest 50 channel posts and restores the newest `.enc` backup it finds. It uploads a fresh encrypted database backup every 15 minutes and on shutdown. Keep the encryption key outside Telegram and outside the repository. The backup bot token is separate from the user account session.

## Translation
Set `GOOGLE_TRANSLATE_API_KEY`. Usage: reply to a text message and type `..tr hindi` or `..tr japanese`.

## Commands
`..menu`, `..help`, `..ping`, `..alive`, `..restart`
`..name`, `..bio`, `..username`, `..profile`, `..restore`
`..afk`, `..unafk`, `..afkstatus`, `..autoreply`, `..replyoff`
`..id`, `..info`, `..pin`, `..unpin`, `..dlt <count>`, `..purge` (reply to cutoff)
`..rxn on`, `..rxn off`, `..rxn 😂`
`..ginfo`, `..admins`, `..ban`, `..unban`, `..mute`, `..unmute`
`..coin`, `..dice`, `..quote`, `..choose a b`
`..tr <language>` (reply to text)

## Notes
- Telegram FloodWaits and permission failures can still happen. The app logs errors and handles common rate limits; no program can guarantee zero errors.
- Use only on accounts and chats where you have authorization.
