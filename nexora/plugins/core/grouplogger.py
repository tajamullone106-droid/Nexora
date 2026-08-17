from pyrogram import filters
from pyrogram.types import Message

from nexora.config import LOGGER_ID


def register_grouplogger_handlers(app):

    @app.on_message(
        filters.new_chat_members,
        group=5,
    )
    async def bot_added_to_group(client, message: Message):

        if not message.new_chat_members:
            return

        bot_user = await client.get_me()

        # Check whether Nexora itself was added.
        added = any(
            user.id == bot_user.id
            for user in message.new_chat_members
        )

        if not added:
            return

        group_name = message.chat.title or "Unknown Group"
        chat_id = message.chat.id

        added_by = (
            message.from_user.mention
            if message.from_user
            else "Unknown"
        )

        added_by_id = (
            message.from_user.id
            if message.from_user
            else "Unknown"
        )

        text = (
            "🚀 **Nexora Added to New Group**\n\n"
            f"👥 **Group:** {group_name}\n"
            f"🆔 **Chat ID:** `{chat_id}`\n\n"
            f"👤 **Added By:** {added_by}\n"
            f"🆔 **User ID:** `{added_by_id}`"
        )

        try:
            await client.send_message(
                LOGGER_ID,
                text,
            )

            print(
                f"📋 Group logged | "
                f"name={group_name} | "
                f"chat_id={chat_id}"
            )

        except Exception as e:
            print(
                f"❌ Logger error: "
                f"{type(e).__name__}: {e}"
            )

    print("📋 Group logger loaded")
