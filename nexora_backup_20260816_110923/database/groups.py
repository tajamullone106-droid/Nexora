from datetime import datetime, timezone

from nexora.database.mongo import get_db


DEFAULT_SETTINGS = {
    "welcome_enabled": False,
    "goodbye_enabled": False,
    "anti_link": False,
    "anti_spam": False,
    "warn_limit": 3,
    "language": "en",
}


async def get_group(chat_id: int):
    db = await get_db()

    return await db.groups.find_one({
        "chat_id": chat_id
    })


async def create_group(chat_id: int, title: str, chat_type: str):
    db = await get_db()

    existing = await get_group(chat_id)

    if existing:
        return existing

    group = {
        "chat_id": chat_id,
        "title": title,
        "type": chat_type,
        "created_at": datetime.now(timezone.utc),
        **DEFAULT_SETTINGS,
    }

    await db.groups.insert_one(group)

    return group


async def update_group(chat_id: int, **settings):
    db = await get_db()

    await db.groups.update_one(
        {"chat_id": chat_id},
        {"$set": settings},
        upsert=True,
    )

    return await get_group(chat_id)
