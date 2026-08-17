import asyncio

from pyrogram import Client, filters
import os
from pyrogram.enums import ChatType, ChatMemberStatus
from pyrogram.types import ChatPermissions
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from nexora.config import API_ID, API_HASH, BOT_TOKEN

from nexora.plugins.admin import warnings

from nexora.plugins.admin import antiflood

from nexora.plugins.admin import antilink

from nexora.plugins.core import group

from nexora.plugins.admin import badwords
from nexora.plugins.admin import globalban
from nexora.plugins.admin import afk

from nexora.plugins.admin import welcome

from nexora.plugins.admin import goodbye

from nexora.plugins.admin import antipromo
from nexora.plugins.admin import quote

from nexora.plugins.core import usercache

from nexora.plugins.admin import filters as filter_plugin

from nexora.plugins.admin import moderation
from nexora.plugins.admin import report
from nexora.plugins.core import grouplogger

from nexora.database.warnings import (
    get_expired_temp_mutes,
    remove_temp_mute,
)

from nexora.database.sudo import (
    is_sudo,
    add_sudo,
    remove_sudo,
    add_gban,
    remove_gban,
    is_gbanned,
    get_sudo_users,
)


app = Client(
    "Nexora",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
)


async def is_bot_owner(user_id):
    return int(user_id) == int(os.getenv("OWNER_ID", "0"))


async def is_gban_allowed(user_id):
    if await is_bot_owner(user_id):
        return True

    return await is_sudo(user_id)


async def is_full_admin(client, message):
    if not message.from_user:
        return False

    try:
        member = await client.get_chat_member(
            message.chat.id,
            message.from_user.id,
        )

        if member.status == ChatMemberStatus.OWNER:
            return True

        if member.status != ChatMemberStatus.ADMINISTRATOR:
            return False

        privileges = member.privileges

        if not privileges:
            return False

        return all([
            privileges.can_delete_messages,
            privileges.can_restrict_members,
            privileges.can_promote_members,
            privileges.can_change_info,
            privileges.can_invite_users,
        ])

    except Exception as e:
        print(f"❌ Admin permission check error: {e}")
        return False


@app.on_message(filters.command("start"))
async def start_command(client, message):
    print(f"📩 /start received from {message.from_user.id}")

    # Small response when /start is used inside a group
    if message.chat.type in (
        ChatType.GROUP,
        ChatType.SUPERGROUP,
    ):
        user = message.from_user

        if user:
            name = user.first_name or "User"
            mention = user.mention
        else:
            name = "User"
            mention = "User"

        await message.reply_text(
            f"🔒 **Hello {mention}, Nexora is active in this group.**"
        )
        return

    # Full welcome for private chat
    buttons = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "➕  Add Me To Your Group",
                url=f"https://t.me/{client.me.username}?startgroup=true"
            )
        ],
        [
            InlineKeyboardButton(
                "📢 Updates",
                url="https://t.me/AxizUpdates"
            ),
            InlineKeyboardButton(
                "💬 Support",
                url="https://t.me/AxizSupport"
            )
        ],
        [
            InlineKeyboardButton(
                "📚 Help",
                callback_data="nexora_help"
            )
        ]
    ])

    await message.reply_text(
        "⚡ **Welcome to Nexora!**\n\n"
        "🛡️ Advanced Telegram group management bot.\n\n"
        "Add Nexora to your group and protect, "
        "moderate and manage your community easily.",
        reply_markup=buttons
    )


@app.on_callback_query(filters.regex("^nexora_help$"))
async def nexora_help_callback(client, callback_query):

    buttons = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🧭 General",
                callback_data="nexora_general"
            )
        ],
        [
            InlineKeyboardButton(
                "🛠️ Setup & Filters",
                callback_data="nexora_setup"
            )
        ],
        [
            InlineKeyboardButton(
                "🛡️ Moderation",
                callback_data="nexora_moderation"
            )
        ],
        [
            InlineKeyboardButton(
                "🔐 Exemptions",
                callback_data="nexora_exemptions"
            )
        ],
        [
            InlineKeyboardButton(
                "⬅️ Back to Menu",
                callback_data="nexora_home"
            )
        ]
    ])

    await callback_query.message.edit_text(
        "📚 **Nexora Help & Commands**\n\n"
        "⚡ Choose a category below to explore Nexora's commands.",
        reply_markup=buttons
    )

    await callback_query.answer()


@app.on_callback_query(filters.regex("^nexora_general$"))
async def nexora_general_callback(client, callback_query):

    buttons = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "⬅️ Back",
                callback_data="nexora_help"
            )
        ]
    ])

    await callback_query.message.edit_text(
        "🧭 **General Commands**\n\n"
        "/start — Open Nexora\n"
        "/help — Open help menu\n"
        "/id — Get ID\n"
        "/info — Get user information\n"
        "/admins — List administrators\n"
        "/rules — View group rules",
        reply_markup=buttons
    )

    await callback_query.answer()


@app.on_callback_query(filters.regex("^nexora_setup$"))
async def nexora_setup_callback(client, callback_query):

    buttons = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "⬅️ Back",
                callback_data="nexora_help"
            )
        ]
    ])

    await callback_query.message.edit_text(
        "🛠️ **Setup & Filters**\n\n"
        "/badwords — Manage bad-word filter\n"
        "/antiflood — Configure flood protection\n"
        "/antilink — Configure link protection\n"
        "/filter — Add a custom filter\n"
        "/unfilter — Remove a filter\n"
        "/filters — View filters\n"
        "/setwelcome — Set welcome message\n"
        "/welcome — View welcome settings\n"
        "/delwelcome — Delete welcome\n"
        "/setgoodbye — Set goodbye message\n"
        "/goodbye — View goodbye settings\n"
        "/delgoodbye — Delete goodbye",
        reply_markup=buttons
    )

    await callback_query.answer()


@app.on_callback_query(filters.regex("^nexora_moderation$"))
async def nexora_moderation_callback(client, callback_query):

    buttons = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "⬅️ Back",
                callback_data="nexora_help"
            )
        ]
    ])

    await callback_query.message.edit_text(
        "🛡️ **Moderation Commands**\n\n"
        "/ban — Ban a user\n"
        "/unban — Unban a user\n"
        "/kick — Kick a user\n"
        "/mute — Mute a user\n"
        "/unmute — Unmute a user\n"
        "/tmute — Temporary mute\n"
        "/warn — Warn a user\n"
        "/unwarn — Remove warning\n"
        "/warns — View warnings\n"
        "/resetwarns — Reset warnings\n"
        "/purge — Delete messages\n"
        "/del — Delete a message\n"
        "/lock — Lock group\n"
        "/unlock — Unlock group\n"
        "/report — Report a user\n"
        "/promote — Promote user\n"
        "/demote — Demote user",
        reply_markup=buttons
    )

    await callback_query.answer()


@app.on_callback_query(filters.regex("^nexora_exemptions$"))
async def nexora_exemptions_callback(client, callback_query):

    buttons = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "⬅️ Back",
                callback_data="nexora_help"
            )
        ]
    ])

    await callback_query.message.edit_text(
        "🔐 **Exemptions**\n\n"
        "/auth — Authorize a user\n"
        "/unauth — Remove authorization\n\n"
        "Authorized users can be exempted from "
        "the automatic bad-word filter.",
        reply_markup=buttons
    )

    await callback_query.answer()


@app.on_callback_query(filters.regex("^nexora_home$"))
async def nexora_home_callback(client, callback_query):

    buttons = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "➕ Add Me To Your Group",
                url=f"https://t.me/{client.me.username}?startgroup=true"
            )
        ],
        [
            InlineKeyboardButton(
                "📢 Updates",
                url="https://t.me/AxizUpdates"
            ),
            InlineKeyboardButton(
                "💬 Support",
                url="https://t.me/AxizSupport"
            )
        ],
        [
            InlineKeyboardButton(
                "📚 Help",
                callback_data="nexora_help"
            )
        ]
    ])

    await callback_query.message.edit_text(
        "⚡ **Welcome to Nexora!**\n\n"
        "🛡️ Advanced Telegram group management bot.\n\n"
        "Add Nexora to your group and protect, "
        "moderate and manage your community easily.",
        reply_markup=buttons
    )

    await callback_query.answer()


@app.on_message(filters.command("help"))
async def help_command(client, message):
    print(f"📩 /help received from {message.from_user.id}")

    await message.reply_text(
        "🛡️ **Nexora Help**\n\n"
        "🔨 **Moderation**\n"
        "/ban — Ban a user\n"
        "/unban — Unban a user\n"
        "/kick — Kick a user\n"
        "/mute — Mute a user\n"
        "/unmute — Unmute a user\n"
        "/warn — Warn a user\n"
        "/unwarn — Remove a warning\n"
        "/warns — View warnings\n"
        "/resetwarns — Reset warnings\n\n"

        "⚙️ **Management**\n"
        "/promote — Promote a user\n"
        "/demote — Demote a user\n"
        "/lock — Lock the group\n"
        "/unlock — Unlock the group\n"
        "/purge — Delete messages\n"
        "/del — Delete a message\n"
        "/admins — List administrators\n\n"

        "👤 **User**\n"
        "/id — Get user ID\n"
        "/info — Get user information\n\n"

        "🛡️ **Protection**\n"
        "/badwords — Manage bad-word filter\n"
        "/report — Report a user\n\n"

        "📜 **Rules**\n"
        "/setrules — Set group rules\n"
        "/rules — View group rules\n\n"

        "👋 **Group**\n"
        "/welcome — Configure welcome\n"
        "/goodbye — Configure goodbye"
    )


@app.on_message(filters.command("group_test"))
async def group_test(client, message):
    print(
        f"📩 GROUP TEST: "
        f"{message.chat.title} | "
        f"{message.chat.id} | "
        f"{message.chat.type}"
    )

    await message.reply_text(
        "✅  **Nexora can receive group messages!**\n\n"
        f"Chat ID: `{message.chat.id}`\n"
        f"Type: `{message.chat.type}`"
    )


moderation.register_admin_handlers(app)
warnings.register_warning_handlers(app)
filter_plugin.register_filter_handlers(app)
antiflood.register_antiflood_handlers(app)
antilink.register_antilink_handlers(app)
badwords.register_badword_handlers(app)
globalban.register_globalban_handlers(app)
afk.register_afk_handlers(app)
welcome.register_welcome_handlers(app)
goodbye.register_goodbye_handlers(app)
antipromo.register_antipromo_handlers(app)
quote.register_quote_handlers(app)
report.register_report_handlers(app)
grouplogger.register_grouplogger_handlers(app)
usercache.register_usercache_handlers(app)

async def temporary_mute_watcher():
    print("⏱️ Temporary mute watcher started")

    while True:
        try:
            expired_mutes = await get_expired_temp_mutes()

            for mute in expired_mutes:
                chat_id = mute["chat_id"]
                user_id = mute["user_id"]

                try:
                    await app.restrict_chat_member(
                        chat_id,
                        user_id,
                        permissions=ChatPermissions(
                            can_send_messages=True,
                            can_send_media_messages=True,
                            can_send_other_messages=True,
                            can_add_web_page_previews=True,
                        ),
                    )

                    await remove_temp_mute(
                        chat_id,
                        user_id,
                    )

                    print(
                        f"🔊 Automatically unmuted "
                        f"{user_id} in {chat_id}"
                    )

                    try:
                        await app.send_message(
                            chat_id,
                            "🔊 **Temporary mute expired.**\n\n"
                            f"👤 User: `{user_id}`"
                        )
                    except Exception as e:
                        print(
                            f"⚠️ Could not send expiry message: {e}"
                        )

                except Exception as e:
                    print(
                        f"❌ Auto-unmute error "
                        f"{user_id}: {e}"
                    )

        except Exception as e:
            print(f"❌ Mute watcher error: {e}")

        await asyncio.sleep(5)


async def main():
    print("🤖 Launching Nexora...")

    await app.start()

    print("🚀 Nexora is fully online!")

    asyncio.create_task(
        temporary_mute_watcher()
    )

    await asyncio.Event().wait()


app.run(main())
