import asyncio

from pyrogram import Client, filters
from pyrogram.enums import ChatType
from pyrogram.types import ChatPermissions

from nexora.config import API_ID, API_HASH, BOT_TOKEN

from nexora.plugins.admin import warnings

from nexora.plugins.admin import antiflood

from nexora.plugins.admin import antilink

from nexora.plugins.core import group

from nexora.plugins.admin import badwords

from nexora.plugins.admin import welcome

from nexora.plugins.admin import goodbye

from nexora.plugins.admin import antipromo

from nexora.plugins.core import usercache

from nexora.plugins.admin import filters as filter_plugin

from nexora.plugins.admin import moderation

from nexora.database.warnings import (
    get_expired_temp_mutes,
    remove_temp_mute,
)


app = Client(
    "Nexora",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
)


@app.on_message(filters.command("start"))
async def start_command(client, message):
    print(f"📩 /start received from {message.from_user.id}")

    await message.reply_text(
        "⚡  **Nexora is online!**\n\n"
        "Advanced Telegram management is coming.\n\n"
        "Use /help to see available commands."
    )


@app.on_message(filters.command("help"))
async def help_command(client, message):
    print(f"📩 /help received from {message.from_user.id}")

    await message.reply_text(
        "🛡️ **Nexora Help**\n\n"
        "The Nexora management system is being built."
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


@app.on_message(filters.new_chat_members)
async def bot_added(client, message):
    me = await client.get_me()

    if not any(
        user.id == me.id
        for user in message.new_chat_members
    ):
        return

    if message.chat.type not in (
        ChatType.GROUP,
        ChatType.SUPERGROUP,
    ):
        return

    print(
        f"🤖 Nexora added to: "
        f"{message.chat.title} ({message.chat.id})"
    )

    await message.reply_text(
        "⚡  **Nexora has been activated!**\n\n"
        "Your group management system is ready.\n\n"
        "Use `/help` to explore Nexora."
    )


moderation.register_admin_handlers(app)
warnings.register_warning_handlers(app)
filter_plugin.register_filter_handlers(app)
antiflood.register_antiflood_handlers(app)
antilink.register_antilink_handlers(app)
badwords.register_badword_handlers(app)
welcome.register_welcome_handlers(app)
goodbye.register_goodbye_handlers(app)
antipromo.register_antipromo_handlers(app)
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
