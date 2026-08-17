from pyrogram import filters
from pyrogram.types import Message
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from pyrogram.enums import ChatMemberStatus

from nexora.database.mongo import get_db


DEFAULT_WELCOME = (
    "Hey there {first}, and welcome to "
    "{chatname}! How are you?"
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


async def get_welcome(chat_id):
    db = await get_db()

    data = await db["welcome"].find_one(
        {"chat_id": chat_id}
    )

    if not data:
        return None

    return data.get("text")


async def save_welcome(chat_id, text):
    db = await get_db()

    await db["welcome"].update_one(
        {"chat_id": chat_id},
        {
            "$set": {
                "chat_id": chat_id,
                "text": text,
            }
        },
        upsert=True,
    )


async def delete_welcome(chat_id):
    db = await get_db()

    await db["welcome"].delete_one(
        {"chat_id": chat_id}
    )


def format_welcome(text, user, chat):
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


def register_welcome_handlers(app):

    # ─────────────────────────────
    # /setwelcome
    # ─────────────────────────────

    @app.on_message(
        filters.command("setwelcome"),
        group=23,
    )
    async def set_welcome_handler(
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
                "want to use as the welcome.**\n\n"
                "Example:\n"
                "Write your welcome message, "
                "then reply to it with `/setwelcome`."
            )
            return

        welcome_message = (
            message.reply_to_message
        )

        if not welcome_message.text:
            await message.reply_text(
                "⚠️ **The welcome message must "
                "contain text.**"
            )
            return

        await save_welcome(
            message.chat.id,
            welcome_message.text,
        )

        await message.reply_text(
            "✅ **Welcome message saved!**\n\n"
            "Available variables:\n"
            "`{first}` — First name\n"
            "`{last}` — Last name\n"
            "`{username}` — Username\n"
            "`{id}` — User ID\n"
            "`{mention}` — Mention the user\n"
            "`{chatname}` — Group name"
        )

        print(
            f"👋 Welcome saved | "
            f"chat={message.chat.id}"
        )

    # ─────────────────────────────
    # /welcome
    # ─────────────────────────────

    @app.on_message(
        filters.command("welcome"),
        group=23,
    )
    async def welcome_command(
        client,
        message: Message,
    ):
        welcome = await get_welcome(
            message.chat.id
        )

        if not welcome:
            welcome = DEFAULT_WELCOME

        await message.reply_text(
            "👋 **I am welcoming people with "
            "this message:**\n\n"
            f"\"{welcome}\"\n\n"
            "💡 Admins can customize it by "
            "replying to a message with "
            "`/setwelcome`."
        )

    # ─────────────────────────────
    # /delwelcome
    # ─────────────────────────────

    @app.on_message(
        filters.command("delwelcome"),
        group=23,
    )
    async def delete_welcome_handler(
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

        await delete_welcome(
            message.chat.id
        )

        await message.reply_text(
            "🗑️ **Welcome message deleted.**"
        )

    # ─────────────────────────────
    # ─────────────────────────────
    # NEW MEMBER / BOT WELCOME
    # ─────────────────────────────

    @app.on_message(
        filters.new_chat_members,
        group=23,
    )
    async def welcome_new_member(
        client,
        message: Message,
    ):
        me = await client.get_me()

        for user in message.new_chat_members:

            try:
                # ─────────────────────────
                # NEXORA WAS ADDED
                # ─────────────────────────
                if user.id == me.id:
                    text = (
                        "🛡️ **Thanks for adding Nexora!**\n\n"
                        f"👥 **Group:** {message.chat.title or 'this group'}\n\n"
                        "✨ I'm here to help keep your group clean and protected.\n\n"
                        "🔒 **Protection**\n"
                        "• Bad-word filtering\n"
                        "• Spam & link protection\n"
                        "• Member moderation\n"
                        "• Warnings, mutes, bans & kicks\n"
                        "• Message cleanup & management\n\n"
                        "⚙️ **Important:**\n"
                        "Please give Nexora the required admin permissions "
                        "to work properly.\n\n"
                        "📖 Use `/help` to see all available commands."
                    )

                    from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

                    keyboard = InlineKeyboardMarkup(
                        [
                            [
                                InlineKeyboardButton(
                                    "➕ Add Me to a Group",
                                    url=f"https://t.me/{me.username}?startgroup=true"
                                )
                            ],
                            [
                                InlineKeyboardButton(
                                    "📖 Help & Commands",
                                    url=f"https://t.me/{me.username}?start=help"
                                )
                            ]
                        ]
                    )

                    await message.reply_text(
                        text,
                        reply_markup=keyboard
                    )

                    print(
                        f"🛡️ Nexora added to "
                        f"chat={message.chat.id}"
                    )

                # ─────────────────────────
                # NORMAL NEW MEMBER
                # ─────────────────────────
                else:
                    welcome = await get_welcome(
                        message.chat.id
                    )

                    if not welcome:
                        welcome = DEFAULT_WELCOME

                    text = format_welcome(
                        welcome,
                        user,
                        message.chat,
                    )

                    await message.reply_text(text)

                    print(
                        f"👋 Welcomed user={user.id} "
                        f"in chat={message.chat.id}"
                    )

            except Exception as e:
                print(
                    f"❌  Welcome error: "
                    f"{type(e).__name__}: {e}"
                )

    print(
        "👋 Welcome handlers loaded"
    )
