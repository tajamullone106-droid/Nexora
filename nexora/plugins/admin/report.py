from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus


async def is_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        )
    except Exception:
        return False


def register_report_handlers(app):

    @app.on_message(
        filters.command("report"),
        group=30,
    )
    async def report_user(client, message: Message):

        print(
            f"🚨 /report received | chat={message.chat.id}"
        )

        reporter = message.from_user

        if not reporter:
            return

        reported = None

        # ---------------------------------
        # 1. Reply method
        # ---------------------------------
        if message.reply_to_message:
            reported = message.reply_to_message.from_user

        # ---------------------------------
        # 2. Username method
        # /report spam @username
        # ---------------------------------
        elif len(message.command) >= 3:
            username = message.command[-1]

            if username.startswith("@"):
                username = username[1:]

            try:
                reported = await client.get_users(username)
            except Exception:
                reported = None

        if not reported:
            await message.reply_text(
                "⚠️ **Reply to the user's message or provide their username.**\n\n"
                "Examples:\n"
                "`/report spam` — reply to their message\n"
                "`/report spam @username`"
            )
            return

        if reported.id == reporter.id:
            await message.reply_text(
                "⚠️ **You cannot report yourself.**"
            )
            return

        # Don't allow reports against admins.
        if await is_admin(
            client,
            message.chat.id,
            reported.id,
        ):
            await message.reply_text(
                "⚠️ **You can't report an administrator.**"
            )
            return

        # ---------------------------------
        # Reason
        # ---------------------------------
        reason_parts = message.command[1:]

        if (
            reason_parts
            and reason_parts[-1].startswith("@")
        ):
            reason_parts = reason_parts[:-1]

        reason = (
            " ".join(reason_parts).strip()
            if reason_parts
            else "No reason provided."
        )

        reported_name = reported.first_name or "Unknown"

        # ---------------------------------
        # Rose-style admin report
        # ---------------------------------
        report_text = (
            "🚨 **New Report**\n\n"
            f"👤 **User:** {reported_name}\n"
            f"🆔 **ID:** `{reported.id}`\n"
            f"🔗 **Username:** "
            f"`@{reported.username}`\n"
            if reported.username
            else
            "🚨 **New Report**\n\n"
            f"👤 **User:** {reported_name}\n"
            f"🆔 **ID:** `{reported.id}`\n"
        )

        report_text += (
            f"👮 **Reported by:** {reporter.mention}\n"
            f"📝 **Reason:** {reason}"
        )

        try:
            await message.reply_text(
                f"Reported {reported_name} "
                f"[{reported.id}] to admins."
            )

            print(
                f"🚨 Report submitted | "
                f"reported={reported.id} | "
                f"reporter={reporter.id}"
            )

        except Exception as e:
            print(
                f"❌ Report error: "
                f"{type(e).__name__}: {e}"
            )

            await message.reply_text(
                "❌ **Failed to submit the report.**"
            )

    print("🚨 Report handlers loaded")
