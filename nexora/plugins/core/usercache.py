from datetime import datetime, timezone

from pyrogram import filters
from pyrogram.types import Message

from nexora.database.mongo import get_db


async def save_user(user):
    if not user:
        return

    db = await get_db()

    now = datetime.now(timezone.utc)

    await db["users"].update_one(
        {"user_id": user.id},
        {
            "$set": {
                "user_id": user.id,
                "first_name": user.first_name or "",
                "last_name": user.last_name or "",
                "username": user.username or "",
                "is_bot": bool(user.is_bot),
                "last_seen": now,
            },
            "$setOnInsert": {
                "first_seen": now,
            },
        },
        upsert=True,
    )


def register_usercache_handlers(app):

    @app.on_message(
        filters.group,
        group=5,
    )
    async def collect_users(
        client,
        message: Message,
    ):
        try:
            if message.from_user:
                await save_user(message.from_user)

            if message.reply_to_message:
                replied_user = message.reply_to_message.from_user

                if replied_user:
                    await save_user(replied_user)

        except Exception as e:
            print(
                f"❌ User-cache error: "
                f"{type(e).__name__}: {e}"
            )

    print("👥 User database collector loaded")
