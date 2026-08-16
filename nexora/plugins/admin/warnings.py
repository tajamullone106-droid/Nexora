from pyrogram import filters
from pyrogram.types import Message, ChatPermissions
from pyrogram.enums import ChatMemberStatus, ChatType

from nexora.database.warnings import (
    add_warning,
    get_warnings,
    remove_warning,
    reset_warnings,
)


def register_warning_handlers(app):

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
            await message.reply_text("❌ **Admins only.**")
            return False

        return True

    async def get_target(message):
        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Reply to a user's message.**"
            )
            return None

        return message.reply_to_message.from_user

    @app.on_message(filters.command("warn"), group=30)
    async def warn_user(client, message: Message):

        print(f"⚠️ /warn received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        member = await client.get_chat_member(
            message.chat.id,
            target.id,
        )

        if member.status in (
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        ):
            await message.reply_text(
                "⚠️ **I can't warn an administrator.**"
            )
            return

        reason = " ".join(message.command[1:]).strip()

        if not reason:
            reason = "No reason provided"

        await add_warning(
            message.chat.id,
            target.id,
            reason,
        )

        warnings = await get_warnings(
            message.chat.id,
            target.id,
        )

        count = len(warnings)

        # ─────────────────────────
        # 5 WARNINGS → BAN
        # ─────────────────────────

        if count >= 5:

            try:
                await client.ban_chat_member(
                    message.chat.id,
                    target.id,
                )

                await message.reply_text(
                    "🔨 **User banned automatically.**\n\n"
                    f"👤 {target.mention}\n"
                    f"📊 Warnings: **{count}/5**\n"
                    f"📝 Reason: `{reason}`"
                )

                print(
                    f"🔨 Auto-banned {target.id} "
                    f"after {count} warnings"
                )

            except Exception as e:

                print(f"❌ Auto-ban error: {e}")

                await message.reply_text(
                    "⚠️ **5 warnings reached, but I couldn't ban the user.**"
                )

            return

        # ─────────────────────────
        # 3 WARNINGS → MUTE
        # ─────────────────────────

        if count >= 3:

            try:
                await client.restrict_chat_member(
                    message.chat.id,
                    target.id,
                    permissions=ChatPermissions(
                        can_send_messages=False
                    ),
                )

                await message.reply_text(
                    "🔇 **User muted automatically.**\n\n"
                    f"👤 {target.mention}\n"
                    f"📊 Warnings: **{count}/5**\n"
                    f"📝 Reason: `{reason}`\n\n"
                    "⚠️ **3 warnings reached.**"
                )

                print(
                    f"🔇 Auto-muted {target.id} "
                    f"after {count} warnings"
                )

            except Exception as e:

                print(f"❌ Auto-mute error: {e}")

                await message.reply_text(
                    "⚠️ **3 warnings reached, but I couldn't mute the user.**"
                )

            return

        # ─────────────────────────
        # NORMAL WARNING
        # ─────────────────────────

        await message.reply_text(
            "⚠️ **Warning issued.**\n\n"
            f"👤 {target.mention}\n"
            f"📊 Warnings: **{count}/5**\n"
            f"📝 Reason: `{reason}`"
        )

        print(
            f"⚠️ Warned {target.id} "
            f"({count}/5)"
        )

    # ─────────────────────────
    # WARNS
    # ─────────────────────────

    @app.on_message(filters.command("warns"), group=30)
    async def show_warnings(client, message: Message):

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        warnings = await get_warnings(
            message.chat.id,
            target.id,
        )

        if not warnings:
            await message.reply_text(
                f"✅ {target.mention} has **no warnings**."
            )
            return

        text = (
            f"⚠️ **Warnings for {target.mention}**\n\n"
        )

        for index, warning in enumerate(warnings, 1):
            text += (
                f"**{index}.** "
                f"{warning.get('reason', 'No reason')}\n"
            )

        text += f"\n📊 Total: **{len(warnings)}/7**"

        await message.reply_text(text)

    # ─────────────────────────
    # UNWARN
    # ─────────────────────────

    @app.on_message(filters.command("unwarn"), group=30)
    async def unwarn_user(client, message: Message):

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        removed = await remove_warning(
            message.chat.id,
            target.id,
        )

        if not removed:
            await message.reply_text(
                f"ℹ️ {target.mention} has no warnings."
            )
            return

        warnings = await get_warnings(
            message.chat.id,
            target.id,
        )

        await message.reply_text(
            "✅ **Warning removed.**\n\n"
            f"👤 {target.mention}\n"
            f"📊 Warnings: **{len(warnings)}/5**"
        )

    # ─────────────────────────
    # RESET WARNS
    # ─────────────────────────

    @app.on_message(filters.command("resetwarns"), group=30)
    async def reset_user_warnings(client, message: Message):

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        await reset_warnings(
            message.chat.id,
            target.id,
        )

        await message.reply_text(
            "🧹 **Warnings reset.**\n\n"
            f"👤 {target.mention}\n"
            "📊 Warnings: **0/5**"
        )

    print("⚠️ Warning handlers loaded")
