from datetime import datetime, timezone

from nexora.database.mongo import get_db


async def add_warning(chat_id: int, user_id: int, reason: str):
    db = await get_db()
    collection = db["warnings"]

    await collection.update_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        },
        {
            "$push": {
                "warnings": {
                    "reason": reason,
                    "date": datetime.now(timezone.utc),
                }
            }
        },
        upsert=True,
    )


async def get_warnings(chat_id: int, user_id: int):
    db = await get_db()
    collection = db["warnings"]

    data = await collection.find_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        }
    )

    if not data:
        return []

    return data.get("warnings", [])


async def remove_warning(chat_id: int, user_id: int):
    db = await get_db()
    collection = db["warnings"]

    data = await collection.find_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        }
    )

    if not data or not data.get("warnings"):
        return False

    warnings = data["warnings"]

    if len(warnings) == 1:
        await collection.delete_one(
            {
                "chat_id": chat_id,
                "user_id": user_id,
            }
        )
    else:
        await collection.update_one(
            {
                "chat_id": chat_id,
                "user_id": user_id,
            },
            {
                "$pop": {
                    "warnings": 1
                }
            },
        )

    return True


async def reset_warnings(chat_id: int, user_id: int):
    db = await get_db()
    collection = db["warnings"]

    await collection.delete_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        }
    )
# ─────────────────────────────
# TEMPORARY MUTES
# ─────────────────────────────

async def set_temp_mute(chat_id: int, user_id: int, expires_at):
    db = await get_db()
    collection = db["temporary_mutes"]

    await collection.update_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        },
        {
            "$set": {
                "chat_id": chat_id,
                "user_id": user_id,
                "expires_at": expires_at,
            }
        },
        upsert=True,
    )


async def get_temp_mute(chat_id: int, user_id: int):
    db = await get_db()
    collection = db["temporary_mutes"]

    return await collection.find_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        }
    )


async def remove_temp_mute(chat_id: int, user_id: int):
    db = await get_db()
    collection = db["temporary_mutes"]

    await collection.delete_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        }
    )


async def get_expired_temp_mutes():
    db = await get_db()
    collection = db["temporary_mutes"]

    cursor = collection.find(
        {
            "expires_at": {
                "$lte": datetime.now(timezone.utc)
            }
        }
    )

    return await cursor.to_list(length=None)
