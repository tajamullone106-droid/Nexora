from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus

from nexora.database.mongo import get_db


DEFAULT_GOODBYE = (
    "Goodbye {mention}! 👋\n"
    "We'll miss you from {chatname}."
)


async def is_admin(client, message):
    if not message.from_user:
        return False

    member = await client.get_chat_member(
        message.chat.id,
        message.from_user.id,
    )

    return member.status in (
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.OWNER,
    )


async def get_goodbye(chat_id):
    db = await get_db()

    data = await db["goodbye"].find_one(
        {"chat_id": chat_id}
    )

    if not data:
        return None

    return data.get("text")


async def save_goodbye(chat_id, text):
    db = await get_db()

    await db["goodbye"].update_one(
        {"chat_id": chat_id},
        {
            "$set": {
                "chat_id": chat_id,
                "text": text,
            }
        },
        upsert=True,
    )


async def delete_goodbye(chat_id):
    db = await get_db()

    await db["goodbye"].delete_one(
        {"chat_id": chat_id}
    )


def format_goodbye(text, user, chat):
    first = user.first_name or ""
    last = user.last_name or ""

    username = (
        f"@{user.username}"
        if user.username
        else ""
    )

    replacements = {
        "{first}": first,
        "{last}": last,
        "{username}": username,
        "{id}": str(user.id),
        "{mention}": user.mention,
        "{chatname}": chat.title or "",
    }

    for key, value in replacements.items():
        text = text.replace(
            key,
            value,
        )

    return text


def register_goodbye_handlers(app):

    # ─────────────────────────────
    # /setgoodbye
    # ─────────────────────────────

    @app.on_message(
        filters.command("setgoodbye"),
        group=24,
    )
    async def set_goodbye_handler(
        client,
        message: Message,
    ):
        if not await is_admin(
            client,
            message,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Reply to the message you "
                "want to use as the goodbye.**\n\n"
                "Example:\n"
                "Write your goodbye message, "
                "then reply to it with `/setgoodbye`."
            )
            return

        goodbye_message = (
            message.reply_to_message
        )

        if not goodbye_message.text:
            await message.reply_text(
                "⚠️ **The goodbye message must "
                "contain text.**"
            )
            return

        await save_goodbye(
            message.chat.id,
            goodbye_message.text,
        )

        await message.reply_text(
            "✅ **Goodbye message saved!**\n\n"
            "Available variables:\n"
            "`{first}` — First name\n"
            "`{last}` — Last name\n"
            "`{username}` — Username\n"
            "`{mention}` — Mention the user\n"
            "`{id}` — User ID\n"
            "`{chatname}` — Group name"
        )

        print(
            f"👋 Goodbye saved | "
            f"chat={message.chat.id}"
        )

    # ─────────────────────────────
    # /goodbye
    # ─────────────────────────────

    @app.on_message(
        filters.command("goodbye"),
        group=24,
    )
    async def goodbye_command(
        client,
        message: Message,
    ):
        goodbye = await get_goodbye(
            message.chat.id
        )

        if not goodbye:
            goodbye = DEFAULT_GOODBYE

        await message.reply_text(
            "👋 **I am saying goodbye with "
            "this message:**\n\n"
            f"\"{goodbye}\"\n\n"
            "💡 Admins can customize it by "
            "replying to a message with "
            "`/setgoodbye`."
        )

    # ─────────────────────────────
    # /delgoodbye
    # ─────────────────────────────

    @app.on_message(
        filters.command("delgoodbye"),
        group=24,
    )
    async def delete_goodbye_handler(
        client,
        message: Message,
    ):
        if not await is_admin(
            client,
            message,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        await delete_goodbye(
            message.chat.id
        )

        await message.reply_text(
            "🗑️ **Goodbye message deleted.**"
        )

    # ─────────────────────────────
    # MEMBER LEFT
    # ─────────────────────────────

    @app.on_message(
        filters.left_chat_member,
        group=24,
    )
    async def goodbye_member(
        client,
        message: Message,
    ):
        goodbye = await get_goodbye(
            message.chat.id
        )

        if not goodbye:
            goodbye = DEFAULT_GOODBYE

        user = message.left_chat_member

        if not user:
            return

        text = format_goodbye(
            goodbye,
            user,
            message.chat,
        )

        try:
            await message.reply_text(
                text
            )

            print(
                f"👋 Goodbye sent | "
                f"user={user.id} | "
                f"chat={message.chat.id}"
            )

        except Exception as e:
            print(
                f"❌ Goodbye error: "
                f"{type(e).__name__}: {e}"
            )

    print(
        "👋 Goodbye handlers loaded"
    )
