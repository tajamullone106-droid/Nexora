from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ChatType

from nexora.database.mongo import get_db


LINK_PATTERN = r"(?i)(https?://|www\.|t\.me/|telegram\.me/|www\.)"


async def is_admin(client, message):
    if message.chat.type not in (
        ChatType.GROUP,
        ChatType.SUPERGROUP,
    ):
        return False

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


async def get_antilink_status(chat_id):
    db = await get_db()

    data = await db["settings"].find_one(
        {"chat_id": chat_id}
    )

    return bool(data and data.get("antilink", False))


async def set_antilink_status(chat_id, enabled):
    db = await get_db()

    await db["settings"].update_one(
        {"chat_id": chat_id},
        {
            "$set": {
                "antilink": enabled
            }
        },
        upsert=True,
    )


def register_antilink_handlers(app):

    # ─────────────────────────────
    # /antilink
    # ─────────────────────────────

    @app.on_message(
        filters.command("antilink"),
        group=21,
    )
    async def antilink_command(client, message: Message):

        if not await is_admin(client, message):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        if len(message.command) < 2:
            status = await get_antilink_status(
                message.chat.id
            )

            current = "ON 🟢" if status else "OFF 🔴"

            await message.reply_text(
                "🔗 **Anti-Link Settings**\n\n"
                f"Status: **{current}**\n\n"
                "Use:\n"
                "`/antilink on`\n"
                "`/antilink off`"
            )
            return

        option = message.command[1].lower()

        if option == "on":

            await set_antilink_status(
                message.chat.id,
                True,
            )

            await message.reply_text(
                "🔗 **Anti-Link enabled.**\n\n"
                "🚫 Members cannot send links."
            )

        elif option == "off":

            await set_antilink_status(
                message.chat.id,
                False,
            )

            await message.reply_text(
                "🔗 **Anti-Link disabled.**"
            )

        else:

            await message.reply_text(
                "⚠️ **Invalid option.**\n\n"
                "Use:\n"
                "`/antilink on`\n"
                "`/antilink off`"
            )

    # ─────────────────────────────
    # LINK DETECTOR
    # ─────────────────────────────

    @app.on_message(
        filters.group
        & filters.regex(LINK_PATTERN),
        group=21,
    )
    async def detect_link(client, message: Message):

        if not message.from_user:
            return

        enabled = await get_antilink_status(
            message.chat.id
        )

        if not enabled:
            return

        try:
            member = await client.get_chat_member(
                message.chat.id,
                message.from_user.id,
            )

            if member.status in (
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.OWNER,
            ):
                return

            await message.delete()

            print(
                f"🔗 Link deleted | "
                f"user={message.from_user.id} | "
                f"chat={message.chat.id}"
            )

        except Exception as e:
            print(
                f"❌ Anti-link error: "
                f"{type(e).__name__}: {e}"
            )

    print("🔗 Anti-link handlers loaded")
