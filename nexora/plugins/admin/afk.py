from datetime import datetime, timezone

from pyrogram import filters
from pyrogram.types import Message


AFK_USERS = {}


def format_duration(seconds):
    seconds = int(seconds)

    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)

    parts = []

    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")

    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")

    if minutes:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")

    if not parts:
        parts.append(f"{seconds} second{'s' if seconds != 1 else ''}")

    return " ".join(parts[:2])


def register_afk_handlers(app):

    @app.on_message(
        filters.command("afk"),
        group=20,
    )
    async def afk_command(client, message: Message):
        if not message.from_user:
            return

        key = (message.chat.id, message.from_user.id)

        AFK_USERS[key] = datetime.now(timezone.utc)

        print(
            f"💤 AFK enabled | "
            f"user={message.from_user.id} | "
            f"chat={message.chat.id}"
        )

        await message.reply_text(
            f"👤 {message.from_user.mention} "
            f"is now **away from the keyboard.**"
        )

    @app.on_message(
        filters.group,
        group=-100,
    )
    async def afk_return(client, message: Message):

        if not message.from_user:
            return

        key = (message.chat.id, message.from_user.id)

        print(
            f"🔎 AFK checker | "
            f"user={message.from_user.id} | "
            f"chat={message.chat.id}"
        )

        if key not in AFK_USERS:
            return

        if message.text and message.text.startswith("/afk"):
            return

        started_at = AFK_USERS.pop(key)

        duration = (
            datetime.now(timezone.utc) - started_at
        ).total_seconds()

        formatted = format_duration(duration)

        print(
            f"👋 AFK returned | "
            f"user={message.from_user.id} | "
            f"duration={formatted}"
        )

        await message.reply_text(
            f"👋 {message.from_user.mention} "
            f"was AFK for **{formatted}.**"
        )

    print("💤 AFK handlers loaded successfully")
