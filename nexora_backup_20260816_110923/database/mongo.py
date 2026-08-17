from motor.motor_asyncio import AsyncIOMotorClient

from nexora.config import MONGO_URI, MONGO_DB


_client = None
_db = None


async def get_db():
    global _client, _db

    if _db is None:
        if not MONGO_URI:
            raise RuntimeError("MONGO_URI is not configured.")

        _client = AsyncIOMotorClient(MONGO_URI)

        await _client.admin.command("ping")

        _db = _client[MONGO_DB]

        print("✅ MongoDB connected!")

    return _db
