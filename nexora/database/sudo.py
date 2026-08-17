from nexora.database.mongo import get_db


async def is_sudo(user_id):
    db = await get_db()

    return bool(
        await db["sudo_users"].find_one(
            {"user_id": int(user_id)}
        )
    )


async def add_sudo(user_id):
    db = await get_db()

    await db["sudo_users"].update_one(
        {"user_id": int(user_id)},
        {"$set": {"user_id": int(user_id)}},
        upsert=True,
    )


async def remove_sudo(user_id):
    db = await get_db()

    result = await db["sudo_users"].delete_one(
        {"user_id": int(user_id)}
    )

    return result.deleted_count > 0


async def get_sudo_users():
    db = await get_db()

    return await db["sudo_users"].find(
        {}
    ).to_list(length=1000)


async def add_gban(user_id):
    db = await get_db()

    await db["global_bans"].update_one(
        {"user_id": int(user_id)},
        {"$set": {"user_id": int(user_id)}},
        upsert=True,
    )


async def remove_gban(user_id):
    db = await get_db()

    result = await db["global_bans"].delete_one(
        {"user_id": int(user_id)}
    )

    return result.deleted_count > 0


async def is_gbanned(user_id):
    db = await get_db()

    return bool(
        await db["global_bans"].find_one(
            {"user_id": int(user_id)}
        )
    )
