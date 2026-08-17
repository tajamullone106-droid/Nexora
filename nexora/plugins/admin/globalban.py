import os

from pyrogram import filters
from pyrogram.enums import ChatType
from pyrogram.types import Message

from nexora.database.sudo import (
    is_sudo,
    add_sudo,
    remove_sudo,
    add_gban,
    remove_gban,
    is_gbanned,
    get_sudo_users,
)


def get_owner_id():
    return int(os.getenv("OWNER_ID", "0"))


def is_owner(user_id):
    return int(user_id) == get_owner_id()


async def can_manage_gban(user_id):
    if is_owner(user_id):
        return True
    return await is_sudo(user_id)


def parse_numeric_id(message):
    if len(message.command) < 2:
        return None

    value = message.command[1].strip()

    if not value.lstrip("-").isdigit():
        return None

    return int(value)


def register_globalban_handlers(app):

    # ========================================================
    # /sudo
    # ========================================================

    @app.on_message(filters.command("sudo"), group=-10)
    async def sudo_command(client, message: Message):

        if not message.from_user:
            return

        if not is_owner(message.from_user.id):
            await message.reply_text(
                "❌ **Owner only.**"
            )
            return

        user_id = parse_numeric_id(message)

        if user_id is None:
            await message.reply_text(
                "⚠️ **Usage:**\n"
                "`/sudo <numeric_id>`"
            )
            return

        if is_owner(user_id):
            await message.reply_text(
                "ℹ️ **The owner is already fully trusted.**"
            )
            return

        await add_sudo(user_id)

        await message.reply_text(
            "🛡️ **Sudo user added.**\n\n"
            f"👤 ID: `{user_id}`\n\n"
            "Sudo permissions: **GBAN / UNGBAN only.**"
        )

    # ========================================================
    # /unsudo
    # ========================================================

    @app.on_message(filters.command("unsudo"), group=-10)
    async def unsudo_command(client, message: Message):

        if not message.from_user:
            return

        if not is_owner(message.from_user.id):
            await message.reply_text(
                "❌ **Owner only.**"
            )
            return

        user_id = parse_numeric_id(message)

        if user_id is None:
            await message.reply_text(
                "⚠️ **Usage:**\n"
                "`/unsudo <numeric_id>`"
            )
            return

        removed = await remove_sudo(user_id)

        if removed:
            await message.reply_text(
                "🔓 **Sudo access removed.**\n\n"
                f"👤 ID: `{user_id}`"
            )
        else:
            await message.reply_text(
                "ℹ️ **That user is not a sudo user.**"
            )

    # ========================================================
    # /gban
    # ========================================================

    @app.on_message(filters.command("gban"), group=-10)
    async def gban_command(client, message: Message):

        if not message.from_user:
            return

        if not await can_manage_gban(message.from_user.id):
            await message.reply_text(
                "❌ **Owner or sudo only.**"
            )
            return

        user_id = parse_numeric_id(message)

        if user_id is None:
            await message.reply_text(
                "⚠️ **Usage:**\n"
                "`/gban <numeric_id>`"
            )
            return

        if is_owner(user_id):
            await message.reply_text(
                "🛡️ **The bot owner cannot be globally banned.**"
            )
            return

        if await is_gbanned(user_id):
            await message.reply_text(
                "ℹ️ **This user is already globally banned.**"
            )
            return

        await add_gban(user_id)

        await message.reply_text(
            "🔨 **Global ban added.**\n\n"
            f"👤 ID: `{user_id}`"
        )

    # ========================================================
    # /ungban
    # ========================================================

    @app.on_message(filters.command("ungban"), group=-10)
    async def ungban_command(client, message: Message):

        if not message.from_user:
            return

        if not await can_manage_gban(message.from_user.id):
            await message.reply_text(
                "❌ **Owner or sudo only.**"
            )
            return

        user_id = parse_numeric_id(message)

        if user_id is None:
            await message.reply_text(
                "⚠️ **Usage:**\n"
                "`/ungban <numeric_id>`"
            )
            return

        removed = await remove_gban(user_id)

        if removed:
            await message.reply_text(
                "🔓 **Global ban removed.**\n\n"
                f"👤 ID: `{user_id}`"
            )
        else:
            await message.reply_text(
                "ℹ️ **This user is not globally banned.**"
            )

    # ========================================================
    # GLOBAL BAN ENFORCEMENT
    # ========================================================

    @app.on_message(
        filters.group,
        group=5,
    )
    async def enforce_global_ban(client, message: Message):

        if not message.from_user:
            return

        user_id = message.from_user.id

        if is_owner(user_id):
            return

        try:
            if not await is_gbanned(user_id):
                return

            try:
                await message.delete()
            except Exception:
                pass

            try:
                await client.ban_chat_member(
                    message.chat.id,
                    user_id,
                )
            except Exception as e:
                print(
                    f"⚠️ Could not ban GBAN user "
                    f"{user_id} in {message.chat.id}: {e}"
                )

            print(
                f"🔨 GBAN enforced | "
                f"user={user_id} | "
                f"chat={message.chat.id}"
            )

        except Exception as e:
            print(
                f"❌ GBAN enforcement error: {e}"
            )

    print("🛡️ Global-ban handlers loaded successfully")
