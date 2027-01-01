"""Shared symbol artwork and bounded, path-free custom thumbnails."""

import base64
import binascii
import os
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


# The original IDs remain valid in existing recovery journals.
SYMBOLS = {
    "⭐": ("star", "Star", "Estrella"), "♥": ("heart", "Heart", "Corazón"),
    "☀": ("ring", "Ring", "Anillo"), "☕": ("planet", "Planet", "Planeta"),
    "⚡": ("bolt", "Lightning", "Rayo"), "♫": ("music", "Music", "Música"),
    "✈": ("plane", "Plane", "Avión"), "☘": ("plant", "Plant", "Planta"),
    "⚽": ("football", "Football", "Fútbol"),
}
MAX_INPUT = 8 * 1024 * 1024
MAX_THUMBNAIL = 96
PREFIX = "png:"
EMOJIS = ("😀", "😍", "😎", "🥳", "🤔", "🤩", "🐱", "🐶", "🦊", "🐼", "🌈", "🌻",
          "🌙", "🔥", "💎", "🎨", "🎮", "🎧", "📚", "💻", "🚀", "🏆", "💡", "🎁")


def encode_thumbnail(image):
    image = image.crop(image.getbbox())
    image.thumbnail((MAX_THUMBNAIL, MAX_THUMBNAIL), Image.Resampling.LANCZOS)
    image.info.clear()
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return PREFIX + base64.b64encode(buffer.getvalue()).decode("ascii")


@lru_cache(maxsize=32)
def emoji_image(character):
    font = ImageFont.truetype(str(Path(os.environ["SystemRoot"]) / "Fonts/seguiemj.ttf"), 128)
    image = Image.new("RGBA", (256, 256))
    ImageDraw.Draw(image).text((128, 128), character, font=font, anchor="mm", embedded_color=True)
    return encode_thumbnail(image)


def recolor(mark, color):
    mask = visible_artwork(mark).getchannel("A")
    image = Image.new("RGBA", mask.size, color)
    image.putalpha(mask)
    return encode_thumbnail(image)


def import_symbol(path: Path):
    with path.open("rb") as stream:
        data = stream.read(MAX_INPUT+1)
    if len(data) > MAX_INPUT:
        raise ValueError("Image exceeds 8 MiB.")
    with Image.open(BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as image:
        if max(image.size) > 4096 or getattr(image, "is_animated", False):
            raise ValueError("Expected a still image up to 4096 px.")
        thumbnail = ImageOps.exif_transpose(image).convert("RGBA")
        bounds = thumbnail.getbbox()
        if not bounds:
            raise ValueError("Empty symbol.")
        return encode_thumbnail(thumbnail)


@lru_cache(maxsize=24)
def artwork(mark: str):
    if mark in SYMBOLS:
        path = Path(__file__).resolve().parents[2] / "assets" / "symbols" / (SYMBOLS[mark][0]+".png")
        with Image.open(path) as image:
            return image.convert("RGBA")
    if not mark.startswith(PREFIX) or len(mark) > 60000:
        raise ValueError("Unsupported symbol.")
    try:
        data = base64.b64decode(mark[len(PREFIX):], validate=True)
        with Image.open(BytesIO(data), formats=("PNG",)) as image:
            if max(image.size) > MAX_THUMBNAIL or image.mode != "RGBA" or image.is_animated:
                raise ValueError("Invalid custom thumbnail.")
            return image.copy()
    except (OSError, binascii.Error, Image.DecompressionBombError) as error:
        raise ValueError("Invalid custom thumbnail.") from error


@lru_cache(maxsize=24)
def visible_artwork(mark):
    image = artwork(mark)
    bounds = image.getbbox()
    if not bounds:
        raise ValueError("Empty symbol.")
    return image.crop(bounds)


def validate_symbol(mark):
    if not isinstance(mark, str):
        raise ValueError("Invalid symbol.")
    if mark and mark not in SYMBOLS:
        visible_artwork(mark)
