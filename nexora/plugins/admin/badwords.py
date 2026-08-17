import re
import asyncio
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus

from nexora.database.mongo import get_db
from nexora.database.warnings import add_warning, get_warnings


# ============================================================
# BAD WORDS
# ============================================================

BAD_WORDS = {
    # English
    "asshole",
    "bastard",
    "bitch",
    "bullshit",
    "fuck",
    "fucker",
    "fucking",
    "motherfucker",
    "shit",
    "stupid",
    "idiot",
    "sex",

    # Hindi / Hinglish
    "chutiya",
    "chut",
    "gadha",
    "gandu",
    "gaand",
    "harami",
    "kamina",
    "kamine",
    "kutte",
    "kutta",
    "madarchod",
    "madarchood",
    "mc",
    "bc",
    "bsdk",
    "bkl",
    "pagal",
    "randi",
    "raand",
    "saala",
    "sala",
    "chod",
    "chud",
    "lund",
    "gandwe",
    "bhadwe",
    "behnchood",
    "bhenchood",
    "bhenkilodi",
    "bhenkelode",
    "randike",
    "chuddu",
    "chudlandi",
    "teri maa",
}


# ============================================================
# TEXT NORMALIZER
# ============================================================

def normalize_text(text: str) -> str:
    text = text.lower()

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

    # Remove invisible characters
    text = re.sub(
        r"[\u200b-\u200f\u2060\ufeff]",
        "",
        text,
    )

    # Replace punctuation with spaces
    text = re.sub(r"[\W_]+", " ", text)

    # Remove repeated letters
    text = re.sub(
        r"(.)\1{2,}",
        r"\1",
        text,
    )

    # Join spaced letters:
    # f u c k -> fuck
    words = text.split()
    result = []

    i = 0

    while i < len(words):
        current = words[i]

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
                result.append(combined)
                i = j
                continue

        result.append(current)
        i += 1

    return " ".join(result)


def contains_bad_word(text: str):
    normalized = normalize_text(text)

    for word in BAD_WORDS:
        pattern = (
            r"(?<!\w)"
            + re.escape(word.lower())
            + r"(?!\w)"
        )

        if re.search(pattern, normalized):
            return word

    return None


# ============================================================
# DATABASE
# ============================================================

async def badwords_enabled(chat_id):
    db = await get_db()

    data = await db["settings"].find_one(
        {"chat_id": chat_id}
    )

    if not data:
        return True

    return data.get("badwords", True)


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


# ============================================================
# ADMIN CHECK
# ============================================================

async def is_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(
            chat_id,
            user_id,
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

    except Exception:
        return False


# ============================================================
# HANDLERS
# ============================================================

def register_badword_handlers(app):

    print("🤬 Registering bad-word handlers...")

    # --------------------------------------------------------
    # /badwords
    # --------------------------------------------------------

    @app.on_message(
        filters.command("badwords"),
        group=22,
    )
    async def badwords_command(client, message: Message):

        print(
            f"🤬 /badwords received | "
            f"chat={message.chat.id}"
        )

        if not message.from_user:
            return

        if not await is_admin(
            client,
            message.chat.id,
            message.from_user.id,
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
                "🤬 **Bad-Word Filter**\n\n"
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
                "🤬 **Bad-word filter enabled.**"
            )

            print(
                f"🤬 Badwords ON | "
                f"chat={message.chat.id}"
            )

        elif option == "off":

            await set_badwords(
                message.chat.id,
                False,
            )

            await message.reply_text(
                "🤬 **Bad-word filter disabled.**"
            )

            print(
                f"🤬 Badwords OFF | "
                f"chat={message.chat.id}"
            )

        else:

            await message.reply_text(
                "⚠️ **Usage:**\n"
                "`/badwords on`\n"
                "`/badwords off`"
            )

    # --------------------------------------------------------
    # /auth
    # --------------------------------------------------------

    @app.on_message(
        filters.command("auth"),
        group=24,
    )
    async def auth_command(client, message: Message):

        if not message.from_user:
            return

        if not await is_admin(
            client,
            message.chat.id,
            message.from_user.id,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Reply to a user with:**\n\n"
                "`/auth`"
            )
            return

        target = message.reply_to_message.from_user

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
            f"👤 {target.mention}"
        )

    # --------------------------------------------------------
    # /unauth
    # --------------------------------------------------------

    @app.on_message(
        filters.command("unauth"),
        group=24,
    )
    async def unauth_command(client, message: Message):

        if not message.from_user:
            return

        if not await is_admin(
            client,
            message.chat.id,
            message.from_user.id,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        if not message.reply_to_message:
            await message.reply_text(
                "⚠️ **Reply to a user with:**\n\n"
                "`/unauth`"
            )
            return

        target = message.reply_to_message.from_user

        if not target:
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
                "ℹ️ **This user was not authorized.**"
            )

    # --------------------------------------------------------
    # /authusers
    # --------------------------------------------------------

    @app.on_message(
        filters.command("authusers"),
        group=24,
    )
    async def authusers_command(client, message: Message):

        if not message.from_user:
            return

        if not await is_admin(
            client,
            message.chat.id,
            message.from_user.id,
        ):
            await message.reply_text(
                "❌ **Admins only.**"
            )
            return

        db = await get_db()

        users = await db["badword_auth"].find(
            {"chat_id": message.chat.id}
        ).to_list(length=1000)

        if not users:
            await message.reply_text(
                "🔐 **Authorized Users**\n\n"
                "No users are currently authorized."
            )
            return

        lines = [
            "🔐 **Authorized Users**",
            "",
        ]

        for index, user in enumerate(users, start=1):
            user_id = user.get("user_id")

            if user_id:
                lines.append(
                    f"{index}. `{user_id}`"
                )

        await message.reply_text(
            "\n".join(lines)
        )

    # --------------------------------------------------------
    # AUTOMATIC BAD-WORD DETECTOR
    # --------------------------------------------------------

    @app.on_message(
        filters.group & filters.text,
        group=25,
    )
    async def detect_bad_words(client, message: Message):

        print(
            f"🔎 Badword scanner received message | "
            f"chat={message.chat.id}"
        )

        if not message.from_user:
            print("⚠️ No from_user")
            return

        text = message.text or message.caption or ""

        print(f"📝 Text received: {text!r}")

        if not text:
            print("⚠️ Empty text")
            return

        try:
            enabled = await badwords_enabled(message.chat.id)
            print(f"⚙️ Badwords enabled: {enabled}")

            if not enabled:
                return

            # Bot owner is always exempt from bad-word detection
            if message.from_user.id == 8677960406:
                print(
                    f"👑 Bot owner exempted: "
                    f"{message.from_user.id}"
                )
                return

            if await is_authorized(
                message.chat.id,
                message.from_user.id,
            ):
                print(
                    f"🔓 Authorized user: "
                    f"{message.from_user.id}"
                )
                return

            detected = contains_bad_word(text)

            print(f"🔍 Detection result: {detected!r}")

            if not detected:
                return

            print(
                f"🚨 BAD WORD DETECTED: "
                f"{detected} | "
                f"user={message.from_user.id}"
            )

            await message.delete()

            print("🗑️ Message deleted")

            warning_message = await client.send_message(
                message.chat.id,
                "⚠️ **Bad language detected.**\n"
                f"👤 {message.from_user.mention}",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton(
                            "➕ Add Me",
                            url=f"https://t.me/{client.me.username}?startgroup=true"
                        )
                    ]
                ])
            )

            await asyncio.sleep(10)

            try:
                await warning_message.delete()
            except Exception:
                pass

            print("✅ Warning message sent")

        except Exception as e:
            print(
                f"❌ BADWORD ERROR: "
                f"{type(e).__name__}: {e}"
            )

    print("🤬 Bad-word handlers loaded successfully")
