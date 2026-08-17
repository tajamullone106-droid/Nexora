from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ChatType

from nexora.database.filters import (
    save_filter,
    get_filter,
    remove_filter,
    get_filters,
)


def register_filter_handlers(app):

    async def check_admin(client, message):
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

        if member.status not in (
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return False

        return True

    # ─────────────────────────────
    # FILTER
    # ─────────────────────────────

    @app.on_message(filters.command("filter"), group=10)
    async def add_filter_handler(
        client,
        message: Message,
    ):
        print(
            f"🔧 /filter received | "
            f"chat={message.chat.id}"
        )

        if not await check_admin(client, message):
            return

        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Reply to a sticker, GIF, "
                "photo, video or message.**\n\n"
                "Example:\n"
                "`Reply → /filter me`"
            )
            return

        if len(message.command) < 2:
            await message.reply_text(
                "⚠️ **Give a trigger word.**\n\n"
                "Example:\n"
                "`/filter me`"
            )
            return

        keyword = message.command[1].lower().strip()

        replied = message.reply_to_message

        await save_filter(
            message.chat.id,
            keyword,
            replied.id,
        )

        await message.reply_text(
            "✅ **Filter saved!**\n\n"
            f"🔑 Trigger: `{keyword}`\n"
            "📦 Reply saved successfully."
        )

        print(
            f"✅ Filter saved: "
            f"{keyword} → {replied.id}"
        )

    # ─────────────────────────────
    # UNFILTER
    # ─────────────────────────────

    @app.on_message(filters.command("unfilter"), group=10)
    async def remove_filter_handler(
        client,
        message: Message,
    ):
        if not await check_admin(client, message):
            return

        if len(message.command) < 2:
            await message.reply_text(
                "⚠️ **Usage:** `/unfilter me`"
            )
            return

        keyword = message.command[1].lower().strip()

        removed = await remove_filter(
            message.chat.id,
            keyword,
        )

        if not removed:
            await message.reply_text(
                f"ℹ️ No filter found for `{keyword}`."
            )
            return

        await message.reply_text(
            f"🗑️ **Filter removed:** `{keyword}`"
        )

    # ─────────────────────────────
    # FILTERS LIST
    # ─────────────────────────────

    @app.on_message(filters.command("filters"), group=10)
    async def list_filters(
        client,
        message: Message,
    ):
        if not await check_admin(client, message):
            return

        data = await get_filters(
            message.chat.id
        )

        if not data:
            await message.reply_text(
                "📭 **No filters configured.**"
            )
            return

        text = "🔧 **Group Filters**\n\n"

        for index, item in enumerate(
            data,
            1,
        ):
            text += (
                f"**{index}.** "
                f"`{item['keyword']}`\n"
            )

        await message.reply_text(text)

    # ─────────────────────────────
    # FILTER TRIGGER
    # ─────────────────────────────

    @app.on_message(
        filters.group & filters.text,
        group=10
    )
    async def filter_trigger(
        client,
        message: Message,
    ):
        if not message.text:
            return

        keyword = message.text.strip().lower()

        data = await get_filter(
            message.chat.id,
            keyword,
        )

        if not data:
            return

        try:
            await client.copy_message(
                chat_id=message.chat.id,
                from_chat_id=message.chat.id,
                message_id=data["message_id"],
            )

            print(
                f"📦 Filter triggered: "
                f"{keyword}"
            )

        except Exception as e:
            print(
                f"❌ Filter trigger error: "
                f"{type(e).__name__}: {e}"
            )

    print("🔧 Filter handlers loaded")
