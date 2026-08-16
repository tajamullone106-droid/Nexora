import time
import asyncio
from collections import defaultdict, deque

from pyrogram import filters
from pyrogram.types import Message, ChatPermissions
from pyrogram.enums import ChatMemberStatus

from nexora.database.mongo import get_db


# chat_id -> user_id -> timestamps
message_tracker = defaultdict(
    lambda: defaultdict(deque)
)

# chat_id -> setup information
setup_data = {}


async def get_settings(chat_id):
    db = await get_db()

    return await db["antiflood"].find_one(
        {"chat_id": chat_id}
    )


async def save_settings(
    chat_id,
    limit,
    seconds,
):
    db = await get_db()

    await db["antiflood"].update_one(
        {"chat_id": chat_id},
        {
            "$set": {
                "chat_id": chat_id,
                "enabled": True,
                "limit": limit,
                "seconds": seconds,
            }
        },
        upsert=True,
    )


async def disable_antiflood(chat_id):
    db = await get_db()

    await db["antiflood"].update_one(
        {"chat_id": chat_id},
        {
            "$set": {
                "enabled": False,
            }
        },
        upsert=True,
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


def register_antiflood_handlers(app):

    # ─────────────────────────────
    # /antiflood
    # ─────────────────────────────

    @app.on_message(
        filters.command("antiflood"),
        group=20,
    )
    async def antiflood_command(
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

        if len(message.command) < 2:
            await message.reply_text(
                "⚠️ **Usage:**\n\n"
                "`/antiflood on`\n"
                "`/antiflood off`"
            )
            return

        action = message.command[1].lower()

        if action == "off":

            await disable_antiflood(
                message.chat.id
            )

            setup_data.pop(
                message.chat.id,
                None,
            )

            message_tracker[
                message.chat.id
            ].clear()

            await message.reply_text(
                "🔕 **Anti-Flood disabled.**"
            )

            return

        if action != "on":
            await message.reply_text(
                "⚠️ Use `/antiflood on` "
                "or `/antiflood off`."
            )
            return

        setup_data[
            message.chat.id
        ] = {
            "admin_id": message.from_user.id,
            "step": "limit",
        }

        await message.reply_text(
            "🚨 **Anti-Flood enabled.**\n\n"
            "📩 **How many messages should "
            "be allowed?**\n\n"
            "Reply with a number."
        )

    # ─────────────────────────────
    # SETUP
    # ─────────────────────────────

    @app.on_message(
        filters.group & filters.text,
        group=21,
    )
    async def antiflood_setup(
        client,
        message: Message,
    ):
        chat_id = message.chat.id

        setup = setup_data.get(chat_id)

        if not setup:
            return

        if not message.from_user:
            return

        if (
            message.from_user.id
            != setup["admin_id"]
        ):
            return

        if not await is_admin(
            client,
            message,
        ):
            setup_data.pop(
                chat_id,
                None,
            )
            return

        text = message.text.strip()

        # MESSAGE LIMIT
        if setup["step"] == "limit":

            if not text.isdigit():
                await message.reply_text(
                    "⚠️ **Please reply with a "
                    "number.**\n\n"
                    "Example: `10`"
                )
                return

            limit = int(text)

            if limit < 2:
                await message.reply_text(
                    "⚠️ Minimum limit is "
                    "**2 messages**."
                )
                return

            if limit > 1000:
                await message.reply_text(
                    "⚠️ Maximum limit is "
                    "**1000 messages**."
                )
                return

            setup["limit"] = limit
            setup["step"] = "seconds"

            await message.reply_text(
                "⏱️ **Within how much time?**\n\n"
                "Reply with the time in seconds.\n\n"
                "Example: `5`"
            )

            return

        # TIME
        if setup["step"] == "seconds":

            if not text.isdigit():
                await message.reply_text(
                    "⚠️ **Please reply with the "
                    "time in seconds.**\n\n"
                    "Example: `5`"
                )
                return

            seconds = int(text)

            if seconds < 1:
                await message.reply_text(
                    "⚠️ Minimum time is "
                    "**1 second**."
                )
                return

            if seconds > 300:
                await message.reply_text(
                    "⚠️ Maximum time is "
                    "**300 seconds**."
                )
                return

            limit = setup["limit"]

            await save_settings(
                chat_id,
                limit,
                seconds,
            )

            setup_data.pop(
                chat_id,
                None,
            )

            message_tracker[
                chat_id
            ].clear()

            await message.reply_text(
                "✅ **Anti-Flood configured!**\n\n"
                f"📩 Messages allowed: `{limit}`\n"
                f"⏱️ Time window: `{seconds}` seconds\n\n"
                f"🚨 Sending `{limit}` messages "
                f"within `{seconds}` seconds "
                "will trigger Anti-Flood."
            )

    # ─────────────────────────────
    # FLOOD DETECTOR
    # ─────────────────────────────

    @app.on_message(
        filters.group,
        group=22,
    )
    async def anti_flood(
        client,
        message: Message,
    ):
        if not message.from_user:
            return

        if not message.text and not message.media:
            return

        chat_id = message.chat.id
        user_id = message.from_user.id

        try:
            settings = await get_settings(
                chat_id
            )

            if not settings:
                return

            if not settings.get(
                "enabled",
                False,
            ):
                return

            member = await client.get_chat_member(
                chat_id,
                user_id,
            )

            # Never punish admins
            if member.status in (
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.OWNER,
            ):
                return

            limit = settings.get(
                "limit",
                5,
            )

            seconds = settings.get(
                "seconds",
                5,
            )

            now = time.monotonic()

            timestamps = message_tracker[
                chat_id
            ][user_id]

            timestamps.append(now)

            while (
                timestamps
                and now - timestamps[0]
                > seconds
            ):
                timestamps.popleft()

            if len(timestamps) < limit:
                return

            timestamps.clear()

            await client.restrict_chat_member(
                chat_id,
                user_id,
                permissions=ChatPermissions(
                    can_send_messages=False
                ),
            )

            await message.reply_text(
                "🚨 **Flood detected!**\n\n"
                f"👤 {message.from_user.mention}\n"
                "🔇 User muted for "
                "**60 seconds**."
            )

            print(
                f"🚨 Anti-flood triggered | "
                f"user={user_id} | "
                f"chat={chat_id} | "
                f"limit={limit} | "
                f"time={seconds}"
            )

            await asyncio.sleep(60)

            await client.restrict_chat_member(
                chat_id,
                user_id,
                permissions=ChatPermissions(
                    can_send_messages=True,
                    can_send_media_messages=True,
                    can_send_other_messages=True,
                    can_add_web_page_previews=True,
                ),
            )

            print(
                f"🔊 Anti-flood unmuted | "
                f"user={user_id} | "
                f"chat={chat_id}"
            )

        except Exception as e:
            print(
                f"❌ Anti-flood error: "
                f"{type(e).__name__}: {e}"
            )

    print(
        "🚨 Anti-flood handlers loaded"
    )
