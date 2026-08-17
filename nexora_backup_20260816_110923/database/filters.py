from nexora.database.mongo import get_db


async def save_filter(
    chat_id: int,
    keyword: str,
    message_id: int,
):
    db = await get_db()

    await db["filters"].update_one(
        {
            "chat_id": chat_id,
            "keyword": keyword,
        },
        {
            "$set": {
                "message_id": message_id,
            }
        },
        upsert=True,
    )


async def get_filter(
    chat_id: int,
    keyword: str,
):
    db = await get_db()

    return await db["filters"].find_one(
        {
            "chat_id": chat_id,
            "keyword": keyword,
        }
    )


async def remove_filter(
    chat_id: int,
    keyword: str,
):
    db = await get_db()

    result = await db["filters"].delete_one(
        {
            "chat_id": chat_id,
            "keyword": keyword,
        }
    )

    return result.deleted_count > 0


async def get_filters(chat_id: int):
    db = await get_db()

    return await db["filters"].find(
        {
            "chat_id": chat_id,
        }
    ).to_list(length=100)
