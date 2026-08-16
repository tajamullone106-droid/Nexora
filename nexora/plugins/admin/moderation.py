from pyrogram import filters
from pyrogram.types import Message, ChatPermissions, ChatPrivileges
from pyrogram.enums import ChatMemberStatus, ChatType
from datetime import datetime, timezone, timedelta
from nexora.database.warnings import (
    set_temp_mute,
    remove_temp_mute,
)

def register_admin_handlers(app):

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
        # 1. Reply to a user's message
        if message.reply_to_message:
            target = message.reply_to_message.from_user

            if target:
                return target

        # 2. Username / ID / mention supplied after command
        if len(message.command) >= 2:
            argument = message.command[1].strip()

            # Remove @ from username
            username = argument.lstrip("@")

            try:
                target = await message._client.get_users(username)
                return target
            except Exception:
                pass

        # 3. Telegram text mention
        # Works even when the user has NO username.
        text = message.text or message.caption or ""

        entities = message.entities or message.caption_entities or []

        for entity in entities:
            if str(entity.type) == "MessageEntityType.TEXT_MENTION":
                if entity.user:
                    return entity.user

        await message.reply_text(
            "⚠️ **Reply to a user's message or mention a user.**\\n\\n"
            "Examples:\\n"
            "`/ban @username`\\n"
            "`/ban` → reply to user"
        )

        return None

    async def is_target_admin(client, message, user_id):
        member = await client.get_chat_member(
            message.chat.id,
            user_id,
        )

        return member.status in (
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        )

    # ─────────────────────────────
    # BAN
    # ─────────────────────────────

    @app.on_message(filters.command("ban"))
    async def ban_user(client, message: Message):

        print(f"🔨 /ban received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        if await is_target_admin(client, message, target.id):
            await message.reply_text(
                "⚠️ **I can't ban an administrator.**"
            )
            return

        try:
            await client.ban_chat_member(
                message.chat.id,
                target.id,
            )

            await message.reply_text(
                "🔨 **User banned.**\n\n"
                f"👤 {target.mention}"
            )

            print(f"✅ Banned {target.id}")

        except Exception as e:
            print(f"❌ Ban error: {e}")

            await message.reply_text(
                "❌ **Failed to ban the user.**"
            )

    # ─────────────────────────────
    # UNBAN
    # ─────────────────────────────

    @app.on_message(filters.command("unban"))
    async def unban_user(client, message: Message):

        print(f"♻️ /unban received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        try:
            await client.unban_chat_member(
                message.chat.id,
                target.id,
            )

            await message.reply_text(
                "♻️ **User unbanned.**\n\n"
                f"👤 {target.mention}"
            )

            print(f"✅ Unbanned {target.id}")

        except Exception as e:
            print(f"❌ Unban error: {e}")

            await message.reply_text(
                "❌ **Failed to unban the user.**"
            )

    # ─────────────────────────────
    # KICK
    # ─────────────────────────────

    @app.on_message(filters.command("kick"))
    async def kick_user(client, message: Message):

        print(f"👢 /kick received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        if await is_target_admin(client, message, target.id):
            await message.reply_text(
                "⚠️ **I can't kick an administrator.**"
            )
            return

        try:
            await client.ban_chat_member(
                message.chat.id,
                target.id,
            )

            await client.unban_chat_member(
                message.chat.id,
                target.id,
            )

            await message.reply_text(
                "👢 **User kicked.**\n\n"
                f"👤 {target.mention}"
            )

            print(f"✅ Kicked {target.id}")

        except Exception as e:
            print(f"❌ Kick error: {e}")

            await message.reply_text(
                "❌ **Failed to kick the user.**"
            )

    # ─────────────────────────────
    # MUTE
    # ─────────────────────────────

    @app.on_message(filters.command("mute"))
    async def mute_user(client, message: Message):

        print(f"🔇 /mute received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        if await is_target_admin(client, message, target.id):
            await message.reply_text(
                "⚠️ **I can't mute an administrator.**"
            )
            return

        try:
            await client.restrict_chat_member(
                message.chat.id,
                target.id,
                permissions=ChatPermissions(
                    can_send_messages=False
                ),
            )

            await message.reply_text(
                "🔇 **User muted.**\n\n"
                f"👤 {target.mention}"
            )

            print(f"✅ Muted {target.id}")

        except Exception as e:
            print(f"❌ Mute error: {e}")

            await message.reply_text(
                "❌ **Failed to mute the user.**"
            )

    # ─────────────────────────────
    # UNMUTE
    # ─────────────────────────────

    @app.on_message(filters.command("unmute"))
    async def unmute_user(client, message: Message):

        print(f"🔊 /unmute received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)

        if not target:
            return

        try:
            await client.restrict_chat_member(
                message.chat.id,
                target.id,
                permissions=ChatPermissions(
                    can_send_messages=True,
                    can_send_media_messages=True,
                    can_send_other_messages=True,
                    can_add_web_page_previews=True,
                ),
            )

            await message.reply_text(
                "🔊 **User unmuted.**\n\n"
                f"👤 {target.mention}"
            )

            print(f"✅ Unmuted {target.id}")

        except Exception as e:
            print(f"❌ Unmute error: {e}")

            await message.reply_text(
                "❌ **Failed to unmute the user.**"
            )
       # ─────────────────────────────
    # TEMPORARY MUTE
    # ─────────────────────────────
    @app.on_message(filters.command("tmute"))
    async def temporary_mute(client, message: Message):
        import asyncio
        import re

        print(f"⏱️ /tmute received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)
        if not target:
            return

        if await is_target_admin(client, message, target.id):
            await message.reply_text(
                "⚠️ **I can't mute an administrator.**"
            )
            return

        if len(message.command) < 2:
            await message.reply_text(
                "⚠️ **Usage:** `/tmute 10m`\n\n"
                "Examples:\n"
                "• `/tmute 30s`\n"
                "• `/tmute 10m`\n"
                "• `/tmute 2h`\n"
                "• `/tmute 1d`"
            )
            return

        duration = message.command[1].lower()

        match = re.fullmatch(r"(\d+)(s|m|h|d)", duration)

        if not match:
            await message.reply_text(
                "⚠️ **Invalid duration.**\n\n"
                "Use: `30s`, `10m`, `2h` or `1d`."
            )
            return

        amount = int(match.group(1))
        unit = match.group(2)

        multipliers = {
            "s": 1,
            "m": 60,
            "h": 3600,
            "d": 86400,
        }

        seconds = amount * multipliers[unit]

        if seconds < 10:
            await message.reply_text(
                "⚠️ **Minimum mute duration is 10 seconds.**"
            )
            return

        if seconds > 30 * 86400:
            await message.reply_text(
                "⚠️ **Maximum mute duration is 30 days.**"
            )
            return

        try:
            await client.restrict_chat_member(
                message.chat.id,
                target.id,
                permissions=ChatPermissions(
                    can_send_messages=False
                ),
            )

            await message.reply_text(
                "⏱️ **User temporarily muted.**\n\n"
                f"👤 {target.mention}\n"
                f"⏳ Duration: **{duration}**"
            )

            print(
                f"🔇 Temporarily muted {target.id} "
                f"for {duration}"
            )

            await asyncio.sleep(seconds)

            try:
                await client.restrict_chat_member(
                    message.chat.id,
                    target.id,
                    permissions=ChatPermissions(
                        can_send_messages=True,
                        can_send_media_messages=True,
                        can_send_other_messages=True,
                        can_add_web_page_previews=True,
                    ),
                )

                await client.send_message(
                    message.chat.id,
                    "🔊 **Temporary mute expired.**\n\n"
                    f"👤 {target.mention}"
                )

                print(
                    f"🔊 Automatically unmuted {target.id}"
                )

            except Exception as e:
                print(f"❌ Auto-unmute error: {e}")

        except Exception as e:
            print(f"❌ Temporary mute error: {e}")

            await message.reply_text(
                "❌ **Failed to temporarily mute the user.**\n"
                "Make sure Nexora has the required admin permissions."
            )
    # ─────────────────────────────
    # TEMPORARY MUTE
    # ─────────────────────────────
    @app.on_message(filters.command("tmute"))
    async def temporary_mute(client, message: Message):
        import re

        print(f"⏱️ /tmute received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)
        if not target:
            return

        if await is_target_admin(client, message, target.id):
            await message.reply_text(
                "⚠️ **I can't mute an administrator.**"
            )
            return

        if len(message.command) < 2:
            await message.reply_text(
                "⚠️ **Usage:** `/tmute 10m`\n\n"
                "Examples:\n"
                "• `/tmute 30s`\n"
                "• `/tmute 10m`\n"
                "• `/tmute 2h`\n"
                "• `/tmute 1d`"
            )
            return

        duration = message.command[1].lower()

        match = re.fullmatch(r"(\d+)(s|m|h|d)", duration)

        if not match:
            await message.reply_text(
                "⚠️ **Invalid duration.**\n\n"
                "Use: `30s`, `10m`, `2h` or `1d`."
            )
            return

        amount = int(match.group(1))
        unit = match.group(2)

        multipliers = {
            "s": 1,
            "m": 60,
            "h": 3600,
            "d": 86400,
        }

        seconds = amount * multipliers[unit]

        if seconds < 10:
            await message.reply_text(
                "⚠️ **Minimum mute duration is 10 seconds.**"
            )
            return

        if seconds > 30 * 86400:
            await message.reply_text(
                "⚠️ **Maximum mute duration is 30 days.**"
            )
            return

        expires_at = datetime.now(timezone.utc) + timedelta(
            seconds=seconds
        )

        try:
            await client.restrict_chat_member(
                message.chat.id,
                target.id,
                permissions=ChatPermissions(
                    can_send_messages=False
                ),
            )

            await set_temp_mute(
                message.chat.id,
                target.id,
                expires_at,
            )

            await message.reply_text(
                "⏱️ **User temporarily muted.**\n\n"
                f"👤 {target.mention}\n"
                f"⏳ Duration: **{duration}**"
            )

            print(
                f"🔇 Temporarily muted {target.id} "
                f"for {duration}"
            )

        except Exception as e:
            print(f"❌ Temporary mute error: {e}")

            await message.reply_text(
                "❌ **Failed to temporarily mute the user.**"
            )

    # ─────────────────────────────
    # PURGE
    # ─────────────────────────────
    @app.on_message(filters.command("purge"))
    async def purge_messages(client, message: Message):
        print(f"🧹 /purge received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        # /purge N
        if message.command and len(message.command) > 1:
            try:
                count = int(message.command[1])
            except ValueError:
                await message.reply_text(
                    "⚠️ **Usage:** `/purge 20`"
                )
                return

            if count < 1 or count > 100:
                await message.reply_text(
                    "⚠️ **Choose a number between 1 and 100.**"
                )
                return

            try:
                messages = []

                async for msg in client.get_chat_history(
                    message.chat.id,
                    limit=count + 1,
                ):
                    messages.append(msg.id)

                await client.delete_messages(
                    message.chat.id,
                    messages,
                )

                confirmation = await client.send_message(
                    message.chat.id,
                    f"🧹 **Purged {len(messages)} messages.**"
                )

                import asyncio
                await asyncio.sleep(3)
                await confirmation.delete()

                print(
                    f"✅ Purged {len(messages)} messages "
                    f"from {message.chat.id}"
                )

            except Exception as e:
                print(f"❌ Purge error: {e}")
                await message.reply_text(
                    "❌ **Failed to purge messages.**\n"
                    "Make sure Nexora can delete messages."
                )

            return

        # Reply-based purge
        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Usage:**\n"
                "• `/purge 20` — delete latest 20 messages\n"
                "• Reply to a message with `/purge` — delete from that message onward"
            )
            return

        try:
            start_id = message.reply_to_message.id
            end_id = message.id

            message_ids = list(
                range(start_id, end_id + 1)
            )

            await client.delete_messages(
                message.chat.id,
                message_ids,
            )

            print(
                f"✅ Purged messages {start_id}-{end_id} "
                f"from {message.chat.id}"
            )

        except Exception as e:
            print(f"❌ Purge error: {e}")
    # ─────────────────────────────
    # DELETE
    # ─────────────────────────────
    @app.on_message(filters.command("del"))
    async def delete_message(client, message: Message):
        print(f"🗑️ /del received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Reply to a message with `/del` to delete it.**"
            )
            return

        try:
            await message.reply_to_message.delete()
            await message.delete()

            print(
                f"✅ Deleted message in {message.chat.id}"
            )

        except Exception as e:
            print(f"❌ Delete error: {e}")
    # ─────────────────────────────
    # LOCK
    # ─────────────────────────────

    @app.on_message(filters.command("lock"))
    async def lock_content(client, message: Message):
        print(f"🔒 /lock received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        if len(message.command) < 2:
            await message.reply_text(
                "⚠️ **Usage:**\n"
                "`/lock all`\n"
                "`/lock media`\n"
                "`/lock stickers`\n"
                "`/lock gifs`\n"
                "`/lock links`"
            )
            return

        lock_type = message.command[1].lower()

        if lock_type not in (
            "all",
            "media",
            "stickers",
            "gifs",
            "links",
        ):
            await message.reply_text(
                "⚠️ **Unknown lock type.**"
            )
            return

        from nexora.database.mongo import get_db

        db = await get_db()

        # FULL CHAT LOCK
        if lock_type == "all":
            await client.set_chat_permissions(
                message.chat.id,
                ChatPermissions(
                    can_send_messages=False,
                    can_send_media_messages=False,
                    can_send_other_messages=False,
                    can_add_web_page_previews=False,
                ),
            )

            await db["locks"].update_one(
                {"chat_id": message.chat.id},
                {
                    "$set": {
                        "locks": [
                            "media",
                            "stickers",
                            "gifs",
                            "links",
                        ],
                        "all_locked": True,
                    }
                },
                upsert=True,
            )

            await message.reply_text(
                "🔒 **Chat locked.**\n\n"
                "🚫 Members cannot send messages.\n"
                "🚫 Media locked.\n"
                "🚫 Stickers locked.\n"
                "🚫 GIFs locked.\n"
                "🚫 Links locked.\n\n"
                "👑 **Admins can still talk.**"
            )

            print(
                f"🔒 Full chat lock enabled "
                f"in {message.chat.id}"
            )
            return

        # INDIVIDUAL LOCK
        await db["locks"].update_one(
            {"chat_id": message.chat.id},
            {
                "$addToSet": {
                    "locks": lock_type
                },
                "$set": {
                    "all_locked": False
                },
            },
            upsert=True,
        )

        await message.reply_text(
            f"🔒 **{lock_type.title()} lock enabled.**"
        )

        print(
            f"✅ Locked {lock_type} "
            f"in {message.chat.id}"
        )

    # ─────────────────────────────
    # UNLOCK
    # ─────────────────────────────

    @app.on_message(filters.command("unlock"))
    async def unlock_chat(client, message: Message):
        print(f"🔓 /unlock received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        from nexora.database.mongo import get_db

        db = await get_db()

        # /unlock media
        # /unlock stickers
        # /unlock gifs

        if len(message.command) > 1:
            unlock_type = message.command[1].lower()

            if unlock_type in (
                "media",
                "stickers",
                "gifs",
                "links",
            ):
                await db["locks"].update_one(
                    {"chat_id": message.chat.id},
                    {
                        "$pull": {
                            "locks": unlock_type
                        }
                    },
                )

                await message.reply_text(
                    f"🔓 **{unlock_type.title()} unlocked.**"
                )

                print(
                    f"✅ Unlocked {unlock_type} "
                    f"in {message.chat.id}"
                )
                return

            if unlock_type != "all":
                await message.reply_text(
                    "⚠️ **Unknown unlock type.**"
                )
                return

        # /unlock all
        await client.set_chat_permissions(
            message.chat.id,
            ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
            ),
        )

        await db["locks"].update_one(
            {"chat_id": message.chat.id},
            {
                "$set": {
                    "locks": [],
                    "all_locked": False,
                }
            },
            upsert=True,
        )

        await message.reply_text(
            "🔓 **Chat unlocked.**\n\n"
            "👥 Members can send messages again."
        )

        print(
            f"✅ Full chat unlock "
            f"in {message.chat.id}"
        )
   
    # ─────────────────────────────
    # PROMOTE
    # ─────────────────────────────
    @app.on_message(filters.command("promote"))
    async def promote_user(client, message: Message):
        print(f"👑 /promote received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)
        if not target:
            return

        try:
            member = await client.get_chat_member(
                message.chat.id,
                target.id,
            )

            if member.status == ChatMemberStatus.OWNER:
                await message.reply_text(
                    "⚠️ **This user is already the group owner.**"
                )
                return

            if member.status == ChatMemberStatus.ADMINISTRATOR:
                await message.reply_text(
                    "ℹ️ **This user is already an administrator.**"
                )
                return

            privileges = ChatPrivileges(
                can_manage_chat=True,
                can_delete_messages=True,
                can_restrict_members=True,
                can_invite_users=True,
                can_pin_messages=True,
                can_manage_video_chats=True,
            )

            await client.promote_chat_member(
                message.chat.id,
                target.id,
                privileges=privileges,
            )

            await message.reply_text(
                "👑 **User promoted.**\n\n"
                f"👤 {target.mention}"
            )

            print(f"✅ Promoted {target.id}")

        except Exception as e:
            print(
                f"❌ Promote error: "
                f"{type(e).__name__}: {e}"
            )

            await message.reply_text(
                "❌ **Failed to promote the user.**\n\n"
                f"`{type(e).__name__}: {e}`"
            )
    # ─────────────────────────────
    # DEMOTE
    # ─────────────────────────────
    @app.on_message(filters.command("demote"))
    async def demote_user(client, message: Message):
        print(f"⬇️ /demote received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        target = await get_target(message)
        if not target:
            return

        try:
            member = await client.get_chat_member(
                message.chat.id,
                target.id,
            )

            if member.status == ChatMemberStatus.OWNER:
                await message.reply_text(
                    "⚠️ **I can't demote the group owner.**"
                )
                return

            if member.status != ChatMemberStatus.ADMINISTRATOR:
                await message.reply_text(
                    "ℹ️ **This user isn't an administrator.**"
                )
                return

            privileges = ChatPrivileges(
                can_manage_chat=False,
                can_delete_messages=False,
                can_manage_video_chats=False,
                can_restrict_members=False,
                can_promote_members=False,
                can_change_info=False,
                can_invite_users=False,
                can_pin_messages=False,
                can_post_messages=False,
                can_edit_messages=False,
            )

            await client.promote_chat_member(
                message.chat.id,
                target.id,
                privileges=privileges,
            )

            await message.reply_text(
                "⬇️ **User demoted.**\n\n"
                f"👤 {target.mention}"
            )

            print(f"✅ Demoted {target.id}")

        except Exception as e:
            print(
                f"❌ Demote error: "
                f"{type(e).__name__}: {e}"
            )

            await message.reply_text(
                "❌ **Failed to demote the user.**\n\n"
                f"`{type(e).__name__}: {e}`"
            )
    # ─────────────────────────────
    # ID
    # ─────────────────────────────
    @app.on_message(filters.command("id"), group=30)
    async def show_id(client, message: Message):
        print(f"🆔 /id received | chat={message.chat.id}")

        try:
            # /id @username
            if len(message.command) >= 2:
                username = message.command[1].strip()

                if username.startswith("@"):
                    username = username[1:]

                target = await client.get_users(username)

                display_username = (
                    f"@{target.username}"
                    if target.username
                    else "None"
                )

                await message.reply_text(
                    "🆔 **User Information**\n\n"
                    f"👤 **Name:** {target.mention}\n"
                    f"🔗 **Username:** {display_username}\n"
                    f"🔢 **User ID:** `{target.id}`\n"
                    f"💬 **Chat ID:** `{message.chat.id}`"
                )
                return

            # Reply to a user
            if message.reply_to_message:
                target = message.reply_to_message.from_user

                if target:
                    display_username = (
                        f"@{target.username}"
                        if target.username
                        else "None"
                    )

                    await message.reply_text(
                        "🆔 **User Information**\n\n"
                        f"👤 **Name:** {target.mention}\n"
                        f"🔗 **Username:** {display_username}\n"
                        f"🔢 **User ID:** `{target.id}`\n"
                        f"💬 **Chat ID:** `{message.chat.id}`"
                    )
                    return

            # No target → own ID
            if message.from_user:
                await message.reply_text(
                    "🆔 **ID Information**\n\n"
                    f"👤 **Your ID:** `{message.from_user.id}`\n"
                    f"💬 **Chat ID:** `{message.chat.id}`"
                )
            else:
                await message.reply_text(
                    f"💬 **Chat ID:** `{message.chat.id}`"
                )

        except Exception as e:
            print(
                f"❌ ID error: "
                f"{type(e).__name__}: {e}"
            )

            await message.reply_text(
                "❌ **User not found.**\n\n"
                "Make sure the username is correct."
            )

    # ─────────────────────────────
    # INFO
    # ─────────────────────────────
    @app.on_message(filters.command("info"), group=30)
    async def user_info(client, message: Message):
        print(f"ℹ️ /info received | chat={message.chat.id}")

        try:
            target = None
            cached = None

            # /info <user_id>
            if len(message.command) >= 2:
                try:
                    user_id = int(message.command[1])
                except ValueError:
                    await message.reply_text(
                        "⚠️ **Invalid user ID.**"
                    )
                    return

                # First try Telegram
                try:
                    target = await client.get_users(user_id)
                except Exception:
                    target = None

                # If Telegram can't resolve them, use our database
                if not target:
                    from nexora.database.mongo import get_db

                    db = await get_db()

                    cached = await db["users"].find_one(
                        {"user_id": user_id}
                    )

                    if not cached:
                        await message.reply_text(
                            "❌ **I don't have information "
                            "about this user yet.**\n\n"
                            "Nexora can only show users "
                            "that it has previously seen."
                        )
                        return

            # Reply to a user
            elif message.reply_to_message:
                target = message.reply_to_message.from_user

            # /info without target
            else:
                target = message.from_user

            # Build information from cached data if necessary
            if cached:
                user_id = cached.get("user_id")
                first_name = cached.get("first_name") or "Unknown"
                last_name = cached.get("last_name") or ""
                username_value = cached.get("username") or ""
                is_bot = cached.get("is_bot", False)

                display_name = (
                    f"{first_name} {last_name}".strip()
                )

                username = (
                    f"@{username_value}"
                    if username_value
                    else "None"
                )

                user_link = (
                    f"tg://user?id={user_id}"
                )

                status = "🚪 Not in chat"

                await message.reply_text(
                    "ℹ️ **User Information**\n\n"
                    f"👤 **Name:** {display_name}\n"
                    f"🔗 **Username:** `{username}`\n"
                    f"🆔 **User ID:** `{user_id}`\n"
                    f"🔗 **User Link:** `{user_link}`\n"
                    f"📊 **Status:** {status}\n"
                    f"🤖 **Bot:** `{'Yes' if is_bot else 'No'}`"
                )

                print(
                    f"✅ Cached info shown for {user_id}"
                )
                return

            if not target:
                await message.reply_text(
                    "❌ **Unable to identify the user.**"
                )
                return

            username = (
                f"@{target.username}"
                if target.username
                else "None"
            )

            try:
                member = await client.get_chat_member(
                    message.chat.id,
                    target.id,
                )

                if member.status == ChatMemberStatus.OWNER:
                    status = "👑 Owner"
                elif member.status == ChatMemberStatus.ADMINISTRATOR:
                    status = "🛡️ Administrator"
                elif member.status == ChatMemberStatus.RESTRICTED:
                    status = "🔇 Restricted"
                elif member.status == ChatMemberStatus.BANNED:
                    status = "🚫 Banned"
                elif member.status == ChatMemberStatus.LEFT:
                    status = "🚪 Left"
                else:
                    status = "👤 Member"

            except Exception:
                status = "👤 Not a group member"

            await message.reply_text(
                "ℹ️ **User Information**\n\n"
                f"👤 **Name:** {target.mention}\n"
                f"🔗 **Username:** `{username}`\n"
                f"🆔 **User ID:** `{target.id}`\n"
                f"🔗 **User Link:** "
                f"`tg://user?id={target.id}`\n"
                f"📊 **Status:** {status}\n"
                f"🤖 **Bot:** `{'Yes' if target.is_bot else 'No'}`\n"
                f"💬 **Chat ID:** `{message.chat.id}`"
            )

            print(
                f"✅ Info shown for {target.id}"
            )

        except Exception as e:
            print(
                f"❌ Info error: "
                f"{type(e).__name__}: {e}"
            )

            await message.reply_text(
                "❌ **Failed to retrieve user information.**"
            )

    # ─────────────────────────────
    # ADMINS
    # ─────────────────────────────
    @app.on_message(filters.command("admins"))
    async def list_admins(client, message: Message):
        print(f"👑 /admins received | chat={message.chat.id}")

        if message.chat.type not in (
            ChatType.GROUP,
            ChatType.SUPERGROUP,
        ):
            return

        try:
            admins = []

            async for member in client.get_chat_members(
                message.chat.id
            ):
                user = member.user

                if not user:
                    continue

                if member.status == ChatMemberStatus.OWNER:
                    admins.append(
                        f"👑 Owner — {user.mention}"
                    )

                elif member.status == ChatMemberStatus.ADMINISTRATOR:
                    admins.append(
                        f"🛡️ Admin — {user.mention}"
                    )

            if not admins:
                await message.reply_text(
                    "ℹ️ **No administrators found.**"
                )
                return

            text = "👑 **Group Administrators**\n\n"

            for index, admin in enumerate(admins, 1):
                text += f"**{index}.** {admin}\n"

            await message.reply_text(text)

            print(
                f"✅ Listed {len(admins)} admins "
                f"in {message.chat.id}"
            )

        except Exception as e:
            print(f"❌ Admin list error: {type(e).__name__}: {e}")

            await message.reply_text(
                "❌ **Failed to retrieve administrators.**\n\n"
                f"`{type(e).__name__}: {e}`"
            )
    # ─────────────────────────────
    # SET RULES
    # ─────────────────────────────
    @app.on_message(filters.command("setrules"))
    async def set_group_rules(client, message: Message):
        print(f"📜 /setrules received | chat={message.chat.id}")

        if not await check_admin(client, message):
            return

        if len(message.command) < 2:
            await message.reply_text(
                "⚠️ **Usage:**\n"
                "`/setrules Your group rules here`"
            )
            return

        rules = " ".join(message.command[1:]).strip()

        if not rules:
            await message.reply_text(
                "⚠️ **Please provide some rules.**"
            )
            return

        try:
            from nexora.database.rules import set_rules

            await set_rules(
                message.chat.id,
                rules,
            )

            await message.reply_text(
                "✅ **Group rules updated.**\n\n"
                "Use `/rules` to view them."
            )

            print(
                f"✅ Rules updated for {message.chat.id}"
            )

        except Exception as e:
            print(f"❌ Set rules error: {type(e).__name__}: {e}")

            await message.reply_text(
                "❌ **Failed to save the group rules.**"
            )

    # ─────────────────────────────
    # RULES
    # ─────────────────────────────
    @app.on_message(filters.command("rules"))
    async def show_group_rules(client, message: Message):
        print(f"📜 /rules received | chat={message.chat.id}")

        try:
            from nexora.database.rules import get_rules

            rules = await get_rules(
                message.chat.id
            )

            if not rules:
                await message.reply_text(
                    "📜 **No rules have been set yet.**\n\n"
                    "Admins can use `/setrules` to create them."
                )
                return

            await message.reply_text(
                "📜 **Group Rules**\n\n"
                f"{rules}"
            )

            print(
                f"✅ Rules displayed for {message.chat.id}"
            )

        except Exception as e:
            print(f"❌ Rules error: {type(e).__name__}: {e}")

            await message.reply_text(
                "❌ **Failed to retrieve the group rules.**"
            )
    # ─────────────────────────────
    # URL / LINK LOCK FILTER
    # ─────────────────────────────

    @app.on_message(filters.group)
    async def link_lock_filter(client, message: Message):
        try:
            if not message.from_user:
                return

            from nexora.database.mongo import get_db

            db = await get_db()

            data = await db["locks"].find_one(
                {"chat_id": message.chat.id}
            )

            if not data:
                return

            locks = data.get("locks", [])

            if "links" not in locks:
                return

            member = await client.get_chat_member(
                message.chat.id,
                message.from_user.id,
            )

            if member.status in (
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.OWNER,
            ):
                return

            has_link = False

            if message.entities:
                for entity in message.entities:
                    if entity.type in (
                        "url",
                        "text_link",
                    ):
                        has_link = True
                        break

            if not has_link and message.text:
                text = message.text.lower()

                if (
                    "http://" in text
                    or "https://" in text
                    or "www." in text
                    or "t.me/" in text
                    or "telegram.me/" in text
                ):
                    has_link = True

            if not has_link:
                return

            await message.delete()

            print(
                f"🔗 Deleted locked link from "
                f"{message.from_user.id} "
                f"in {message.chat.id}"
            )

        except Exception as e:
            print(
                f"❌ Link lock error: "
                f"{type(e).__name__}: {e}"
            )

    print("🛡️ Moderation handlers loaded")
