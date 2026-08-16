from nexora.database.mongo import get_db


async def set_rules(chat_id: int, rules: str):
    db = await get_db()

    await db["rules"].update_one(
        {"chat_id": chat_id},
        {"$set": {"rules": rules}},
        upsert=True,
    )


async def get_rules(chat_id: int):
    db = await get_db()

    data = await db["rules"].find_one(
        {"chat_id": chat_id}
    )

    if not data:
        return None

    return data.get("rules")


async def delete_rules(chat_id: int):
    db = await get_db()

    await db["rules"].delete_one(
        {"chat_id": chat_id}
    )
