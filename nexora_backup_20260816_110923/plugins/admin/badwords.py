import re

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus

from nexora.database.warnings import (
    add_warning,
    get_warnings,
)
from nexora.database.mongo import get_db


BAD_WORDS = {
   "asshole",
    "bastard",
    "bitch",
    "bullshit",
    "chutiya",
    "gadha",
    "gaand",
    "gandu",
    "harami",
    "idiot",
    "kamina",
    "kamine",
    "kutte",
    "kutta",
    "madarchod",
    "mc",
    "pagal",
    "randi",
    "saala",
    "sala",
    "stupid",
    "teri maa",
    "ullu",
    "bc",
    "bsdk",
    "bkl",
    "chod",
    "chud",
    "fuck",
    "fucker",
    "motherfucker",
    "shit",
    "chut",
    "bosdike",
    "lund",
    "raand",
    "randi",
    "gaand",
    "madarchood",
    "behnchood",
    "bkl",
    "mc",
    "bc",
    "gandwe"
    "bhadwe"
    "sex"
    "Chuddu"
    "Bhenkilodi"
    "Bhenkelode"
    "Randike"
    "Chudlandi"
}


def normalize_text(text):
    text = text.lower()

    # Common character substitutions
    replacements = {
        "0": "o",
        "1": "i",
        "3": "e",
        "4": "a",
        "5": "s",
        "7": "t",
        "@": "a",
        "$": "s",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    # Remove zero-width / invisible characters
    text = re.sub(
        r"[\u200b-\u200f\u2060\ufeff]",
        "",
        text,
    )

    # Convert punctuation between letters to spaces
    text = re.sub(
        r"[\W_]+",
        " ",
        text,
    )

    # Collapse repeated characters:
    # fuuuck -> fuck
    # boooosda -> bosda
    text = re.sub(
        r"(.)\1{2,}",
        r"\1",
        text,
    )

    # Detect spaced-out words:
    # b o s d a -> bosda
    words = text.split()

    normalized_words = []

    i = 0

    while i < len(words):
        current = words[i]

        # Join sequences of single letters:
        # b o s d a
        if len(current) == 1:
            combined = current
            j = i + 1

            while (
                j < len(words)
                and len(words[j]) == 1
            ):
                combined += words[j]
                j += 1

            if len(combined) >= 3:
                normalized_words.append(
                    combined
                )
                i = j
                continue

        normalized_words.append(current)
        i += 1

    return " ".join(normalized_words).strip()

def contains_bad_word(text):
    normalized = normalize_text(text)

    for word in BAD_WORDS:
        pattern = (
            r"(?<!\w)"
            + re.escape(word)
            + r"(?!\w)"
        )

        if re.search(pattern, normalized):
            return word

    return None


async def badwords_enabled(chat_id):
    db = await get_db()

    data = await db["settings"].find_one(
        {"chat_id": chat_id}
    )

    if not data:
        return True

    return data.get(
        "badwords",
        True,
    )


async def set_badwords(chat_id, enabled):
    db = await get_db()

    await db["settings"].update_one(
        {"chat_id": chat_id},
        {
            "$set": {
                "badwords": enabled
            }
        },
        upsert=True,
    )


async def is_authorized(chat_id, user_id):
    db = await get_db()

    data = await db["badword_auth"].find_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        }
    )

    return bool(data)


async def authorize_user(chat_id, user_id):
    db = await get_db()

    await db["badword_auth"].update_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        },
        {
            "$set": {
                "chat_id": chat_id,
                "user_id": user_id,
            }
        },
        upsert=True,
    )


async def unauthorize_user(chat_id, user_id):
    db = await get_db()

    result = await db["badword_auth"].delete_one(
        {
            "chat_id": chat_id,
            "user_id": user_id,
        }
    )

    return result.deleted_count > 0


async def is_admin(client, message):
    if not message.from_user:
        return False

    member = await client.get_chat_member(
        message.chat.id,
        message.from_user.id,
    )

    return member.status in (
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.OWNER,
    )


def register_badword_handlers(app):

    # ─────────────────────────────
    # /badwords
    # ─────────────────────────────

    @app.on_message(
        filters.command("badwords"),
        group=22,
    )
    async def badwords_settings(
        client,
        message: Message,
    ):
        if not await is_admin(
            client,
            message,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        if len(message.command) < 2:

            enabled = await badwords_enabled(
                message.chat.id
            )

            status = (
                "ON 🟢"
                if enabled
                else "OFF 🔴"
            )

            await message.reply_text(
                "🤬 **Automatic Bad-Word Filter**\n\n"
                f"Status: **{status}**\n\n"
                "Use:\n"
                "`/badwords on`\n"
                "`/badwords off`"
            )

            return

        option = message.command[1].lower()

        if option == "on":

            await set_badwords(
                message.chat.id,
                True,
            )

            await message.reply_text(
                "🤬 **Automatic bad-word filter enabled.**"
            )

        elif option == "off":

            await set_badwords(
                message.chat.id,
                False,
            )

            await message.reply_text(
                "🤬 **Automatic bad-word filter disabled.**"
            )

        else:

            await message.reply_text(
                "⚠️ **Usage:**\n"
                "`/badwords on`\n"
                "`/badwords off`"
            )

    # ─────────────────────────────
    # /auth
    # ─────────────────────────────

    @app.on_message(
        filters.command(
            "auth",
            prefixes="/",
        ),
        group=22,
    )
    async def authorize_command(
        client,
        message: Message,
    ):
        if not await is_admin(
            client,
            message,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Reply to a user with:**\n\n"
                "`/auth@missnexorabot`"
            )
            return

        target = (
            message.reply_to_message.from_user
        )

        if not target:
            await message.reply_text(
                "❌ I couldn't identify that user."
            )
            return

        await authorize_user(
            message.chat.id,
            target.id,
        )

        await message.reply_text(
            "🔓 **User authorized.**\n\n"
            f"👤 {target.mention}\n"
            "They can now use detected "
            "bad words without being punished."
        )

        print(
            f"🔓 Bad-word authorization | "
            f"user={target.id} | "
            f"chat={message.chat.id}"
        )

    # ─────────────────────────────
    # /unauth
    # ─────────────────────────────

    @app.on_message(
        filters.command(
            "unauth",
            prefixes="/",
        ),
        group=22,
    )
    async def unauthorize_command(
        client,
        message: Message,
    ):
        if not await is_admin(
            client,
            message,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Reply to a user with:**\n\n"
                "`/unauth@missnexorabot`"
            )
            return

        target = (
            message.reply_to_message.from_user
        )

        if not target:
            await message.reply_text(
                "❌ I couldn't identify that user."
            )
            return

        removed = await unauthorize_user(
            message.chat.id,
            target.id,
        )

        if removed:
            await message.reply_text(
                "🔒 **User authorization removed.**\n\n"
                f"👤 {target.mention}"
            )
        else:
            await message.reply_text(
                "ℹ️ This user was not authorized."
            )

    # ─────────────────────────────
    # AUTOMATIC DETECTOR
    # ─────────────────────────────

    @app.on_message(
        filters.group & filters.text,
        group=25,
    )
    async def detect_bad_words(
        client,
        message: Message,
    ):
        if not message.from_user:
            return

        enabled = await badwords_enabled(
            message.chat.id
        )

        if not enabled:
            return

        # Authorized users are exempt.
        if await is_authorized(
            message.chat.id,
            message.from_user.id,
        ):
            return

        detected = contains_bad_word(
            message.text or ""
        )

        if not detected:
            return

        try:
            await message.delete()

            await add_warning(
                message.chat.id,
                message.from_user.id,
                "Automatic bad-word filter",
            )

            warnings = await get_warnings(
                message.chat.id,
                message.from_user.id,
            )

            count = len(warnings)

            await client.send_message(
                message.chat.id,
                "⚠️ **Bad language detected.**\n\n"
                f"👤 {message.from_user.mention}\n"
                f"📊 Warnings: **{count}/5**\n"
                "📝 Reason: `Bad language`",
            )

            print(
                f"🤬 Bad word detected | "
                f"user={message.from_user.id} | "
                f"word={detected} | "
                f"warnings={count}"
            )

        except Exception as e:
            print(
                f"❌ Bad-word error: "
                f"{type(e).__name__}: {e}"
            )

    print(
        "🤬 Automatic bad-word handlers loaded"
    )
