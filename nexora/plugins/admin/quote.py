import os
import random
import textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pyrogram import filters
from pyrogram.types import Message


COLORS = {
    "black": "#17151D",
    "white": "#F5F5F5",
    "red": "#D94A4A",
    "blue": "#3978D8",
    "green": "#3E9B67",
    "yellow": "#D9A62E",
    "purple": "#7652A8",
    "pink": "#C95787",
    "orange": "#D97932",
    "cyan": "#369FA8",
}

RANDOM_COLORS = list(COLORS.values())


def font(size, bold=False):
    if bold:
        paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ]
    else:
        paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ]

    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)

    return ImageFont.load_default()


def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, amount):
    return tuple(
        int(a[i] * (1 - amount) + b[i] * amount)
        for i in range(3)
    )


def rounded_avatar(image, size):
    image = image.convert("RGB")
    image.thumbnail((size, size), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (size, size), "white")

    x = (size - image.width) // 2
    y = (size - image.height) // 2

    canvas.paste(image, (x, y))

    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((0, 0, size, size), fill=255)

    result = Image.new("RGB", (size, size))
    result.paste(canvas, (0, 0), mask)

    return result


def wrap_lines(draw, text, fnt, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = word if not current else current + " " + word

        box = draw.textbbox(
            (0, 0),
            test,
            font=fnt,
        )

        if box[2] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)

            current = word

    if current:
        lines.append(current)

    return lines


async def get_avatar(client, user):
    try:
        if not user or not user.photo:
            return None

        file_id = user.photo.big_file_id

        path = await client.download_media(
            file_id,
            file_name="/tmp/nexora_avatar_",
        )

        return path

    except Exception as e:
        print(
            f"⚠️ Quote avatar error: "
            f"{type(e).__name__}: {e}"
        )
        return None


def create_quote(
    name,
    username,
    text,
    color,
    avatar_path=None,
):
    WIDTH = 1200
    HEIGHT = 1200

    base = hex_rgb(color)

    # Full-image soft gradient
    top = mix(base, (255, 255, 255), 0.08)
    bottom = mix(base, (0, 0, 0), 0.18)

    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
    )

    pixels = image.load()

    for y in range(HEIGHT):
        ratio = y / HEIGHT
        current = mix(top, bottom, ratio)

        for x in range(WIDTH):
            pixels[x, y] = current

    # Soft background glow
    glow = Image.new(
        "RGBA",
        (WIDTH, HEIGHT),
        (0, 0, 0, 0),
    )

    gd = ImageDraw.Draw(glow)

    gd.ellipse(
        (-300, -300, 700, 700),
        fill=(255, 255, 255, 28),
    )

    gd.ellipse(
        (700, 700, 1500, 1500),
        fill=(0, 0, 0, 22),
    )

    glow = glow.filter(
        ImageFilter.GaussianBlur(120)
    )

    image = Image.alpha_composite(
        image.convert("RGBA"),
        glow,
    )

    draw = ImageDraw.Draw(image)

    # Fonts
    name_font = font(58, bold=True)
    username_font = font(30)
    text_font = font(58)
    quote_font = font(190, bold=True)

    # Avatar
    AVATAR_SIZE = 145

    if avatar_path and os.path.exists(avatar_path):
        try:
            avatar = Image.open(
                avatar_path
            ).convert("RGB")

            avatar = rounded_avatar(
                avatar,
                AVATAR_SIZE,
            )

            image.paste(
                avatar,
                (75, 75),
            )

            draw = ImageDraw.Draw(image)

            name_x = 255

        except Exception:
            name_x = 80
    else:
        name_x = 80

    # Name
    draw.text(
        (name_x, 78),
        name,
        font=name_font,
        fill="white",
    )

    # Username
    if username:
        draw.text(
            (name_x, 145),
            f"@{username}",
            font=username_font,
            fill=(225, 225, 225),
        )

    # Main quote
    max_width = 980

    lines = wrap_lines(
        draw,
        text,
        text_font,
        max_width,
    )

    # Keep very long messages reasonable
    if len(lines) > 12:
        lines = lines[:12]
        if lines:
            lines[-1] += "…"

    line_height = 82

    total_height = (
        len(lines) * line_height
    )

    start_y = (
        600 - total_height // 2
    )

    for line in lines:
        box = draw.textbbox(
            (0, 0),
            line,
            font=text_font,
        )

        text_width = box[2] - box[0]

        x = (
            WIDTH - text_width
        ) // 2

        draw.text(
            (x, start_y),
            line,
            font=text_font,
            fill="white",
        )

        start_y += line_height

    # Large quotation mark
    draw.text(
        (WIDTH - 190, HEIGHT - 245),
        "”",
        font=quote_font,
        fill=(255, 255, 255, 210),
    )

    # Small bottom branding
    draw.text(
        (75, HEIGHT - 85),
        "NEXORA",
        font=font(25, bold=True),
        fill=(255, 255, 255, 130),
    )

    path = "/tmp/nexora_quote.png"

    image.convert("RGB").save(
        path,
        "PNG",
        optimize=True,
    )

    return path


def parse_args(message):
    args = [
        x.lower().strip()
        for x in message.command[1:]
    ]

    color = "#17151D"
    output = "image"

    if not args:
        return color, output

    for arg in args:

        if arg in ("img", "image", "png"):
            output = "image"
            continue

        if arg in COLORS:
            color = COLORS[arg]
            continue

        if arg in ("r", "random"):
            color = random.choice(
                RANDOM_COLORS
            )
            continue

        if arg.startswith("#") and len(arg) == 7:
            try:
                hex_rgb(arg)
                color = arg
            except Exception:
                pass

    return color, output


def register_quote_handlers(app):

    @app.on_message(
        filters.command("q"),
        group=31,
    )
    async def quote_handler(
        client,
        message: Message,
    ):

        avatar_path = None

        try:
            target = message.reply_to_message

            if not target:
                await message.reply_text(
                    "💬 **Reply to a message with:**\n\n"
                    "`/q`\n"
                    "`/q red`\n"
                    "`/q blue`\n"
                    "`/q r`\n"
                    "`/q #ff5733`\n\n"
                    "Example: reply to someone's message "
                    "and send `/q red`."
                )
                return

            text = (
                target.text
                or target.caption
            )

            if not text:
                await message.reply_text(
                    "❌ This message doesn't contain "
                    "text that I can quote."
                )
                return

            color, output = parse_args(
                message
            )

            user = target.from_user

            if user:
                name = (
                    user.first_name
                    or "Unknown"
                )

                if user.last_name:
                    name += (
                        " " + user.last_name
                    )

                username = user.username

                avatar_path = (
                    await get_avatar(
                        client,
                        user,
                    )
                )
            else:
                name = "Unknown"
                username = None

            path = create_quote(
                name=name,
                username=username,
                text=text,
                color=color,
                avatar_path=avatar_path,
            )

            await message.reply_photo(
                photo=path,
            )

            try:
                os.remove(path)
            except Exception:
                pass

            if avatar_path:
                try:
                    os.remove(
                        avatar_path
                    )
                except Exception:
                    pass

        except Exception as e:

            print(
                f"❌ Quote error: "
                f"{type(e).__name__}: {e}"
            )

            await message.reply_text(
                "❌ Couldn't create the quote.\n\n"
                f"`{type(e).__name__}: {e}`"
            )


    print(
        "💬 Nexora QuotLy-style "
        "quote handlers loaded"
    )
