import re

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus

from nexora.database.mongo import get_db


DEFAULT_PHRASES = [
    "join now",
    "join us",
    "message me",
    "msg me",
    "dm me",
    "contact me",
    "paid here",
    "buy now",
    "promo",
    "promotion",
    "advertise",
    "advertisement",
    "free followers",
    "free likes",
    "free views",
    "click here",
    "check my profile",
    "check my bio",
    "inbox me",
    "text me",
]

URL_PATTERN = re.compile(
    r"(https?://\S+|www\.\S+|t\.me/\S+)",
    re.IGNORECASE,
)


async def get_settings(chat_id):
    db = await get_db()

    return await db["antipromo"].find_one(
        {"chat_id": chat_id}
    )


async def save_settings(chat_id, enabled=True):
    db = await get_db()

    await db["antipromo"].update_one(
        {"chat_id": chat_id},
        {
            "$set": {
                "chat_id": chat_id,
                "enabled": enabled,
            }
        },
        upsert=True,
    )


async def is_admin(client, message):
    if not message.from_user:
        return False

    try:
        member = await client.get_chat_member(
            message.chat.id,
            message.from_user.id,
        )

        return member.status in (
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        )

    except Exception:
        return False


def contains_promotion(text):
    if not text:
        return False

    lowered = text.lower()

    for phrase in DEFAULT_PHRASES:
        if phrase in lowered:
            return True

    if URL_PATTERN.search(text):
        return True

    return False


def register_antipromo_handlers(app):

    # ─────────────────────────────
    # /antipromo
    # ─────────────────────────────

    @app.on_message(
        filters.command("antipromo"),
        group=28,
    )
    async def antipromo_command(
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
            settings = await get_settings(
                message.chat.id
            )

            enabled = (
                settings
                and settings.get(
                    "enabled",
                    False,
                )
            )

            status = (
                "🟢 Enabled"
                if enabled
                else "🔴 Disabled"
            )

            await message.reply_text(
                "🛡️ **Anti-Promotion**\n\n"
                f"Status: **{status}**\n\n"
                "Commands:\n"
                "`/antipromo on`\n"
                "`/antipromo off`"
            )
            return

        action = message.command[1].lower()

        if action == "on":

            await save_settings(
                message.chat.id,
                True,
            )

            await message.reply_text(
                "🛡️ **Anti-Promotion enabled.**\n\n"
                "🚫 Promotional phrases and "
                "promotional links will be "
                "removed."
            )

            return

        if action == "off":

            await save_settings(
                message.chat.id,
                False,
            )

            await message.reply_text(
                "🔕 **Anti-Promotion disabled.**"
            )

            return

        await message.reply_text(
            "⚠️ Use:\n"
            "`/antipromo on`\n"
            "`/antipromo off`"
        )

    # ─────────────────────────────
    # PROMOTION DETECTOR
    # ─────────────────────────────

    @app.on_message(
        filters.group,
        group=29,
    )
    async def detect_promotion(
        client,
        message: Message,
    ):
        settings = await get_settings(
            message.chat.id
        )

        if not settings:
            return

        if not settings.get(
            "enabled",
            False,
        ):
            return

        text = message.text or message.caption

        if not text:
            return

        if not contains_promotion(text):
            return

        # Exempt human admins only
        if message.from_user:
            if not message.from_user.is_bot:
                if await is_admin(
                    client,
                    message,
                ):
                    return
        try:
            await message.delete()

            if message.from_user:
                mention = (
                    message.from_user.mention
                )

                await client.send_message(
                    message.chat.id,
                    "🚫 **Promotional content "
                    "removed.**\n\n"
                    f"👤 {mention}\n"
                    "Please don't send "
                    "advertisements or "
                    "promotional messages here.",
                )

            print(
                f"🚫 Anti-promotion deleted | "
                f"chat={message.chat.id}"
            )

        except Exception as e:
            print(
                f"❌ Anti-promotion error: "
                f"{type(e).__name__}: {e}"
            )

    print(
        "🛡️ Anti-Promotion handlers loaded"
    )
