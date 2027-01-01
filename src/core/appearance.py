"""Validated appearance-only themes, independent of folder customization."""

import ctypes
import json
from pathlib import Path

from PIL import ImageColor

from src.core.icon_generator import normalize_hex_color


PRESETS = {
    "Fold": ("#080F25", "#F2F5FC", "#3B82F6"),
    "Lagoon": ("#06252B", "#E6FAF7", "#14B8A6"),
    "Iris": ("#1D143A", "#F4F0FF", "#8B5CF6"),
    "Rose": ("#30172D", "#FFF0F7", "#F472B6"),
    "Amber": ("#2D211A", "#FFF7E5", "#F59E0B"),
}
FIELDS = ("bg", "inset", "card", "text", "accent")


def mix(a, b, amount):
    return "#%02X%02X%02X" % tuple(round(x+(y-x)*amount)
                                  for x, y in zip(ImageColor.getrgb(a), ImageColor.getrgb(b)))


def luminance(color):
    channels = [v/255 for v in ImageColor.getrgb(color)]
    rgb = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in channels]
    return sum(a*b for a, b in zip(rgb, (.2126, .7152, .0722)))


def ratio(a, b):
    x, y = sorted((luminance(a), luminance(b)))
    return (y+.05)/(x+.05)


def readable(foreground, background):
    if ratio(foreground, background) >= 4.5:
        return foreground
    return max(("#FFFFFF", "#000000"), key=lambda color: ratio(color, background))


def preset(name, dark):
    night, day, accent = PRESETS[name]
    base = night if dark else day
    text = "#F8FAFC" if dark else "#0B1437"
    return dict(bg=base, card=mix(base, text, .055) if dark else "#FFFFFF",
                inset=mix(base, text, .1 if dark else .03), text=text, accent=accent)


def validate(data):
    if not isinstance(data, dict) or set(data) != {"version", "colors", "compact", "square", "sync"}:
        raise ValueError("Invalid theme structure.")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("Unsupported theme version.")
    if any(type(data[key]) is not bool for key in ("compact", "square", "sync")):
        raise ValueError("Invalid theme options.")
    colors = data["colors"]
    if not isinstance(colors, dict) or set(colors) != set(FIELDS):
        raise ValueError("Invalid theme palette.")
    if not all(isinstance(v, str) for v in colors.values()):
        raise ValueError("Invalid theme color.")
    return {**data, "colors": {key: normalize_hex_color(value) for key, value in colors.items()}}


def load(path: Path):
    with path.open("rb") as stream:
        data = stream.read(16385)
    if len(data) > 16384:
        raise ValueError("Theme file too large.")
    return validate(json.loads(data))


def export(path: Path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(validate(data), stream, indent=2)


def system_accent(fallback):
    value = ctypes.c_uint()
    opaque = ctypes.c_int()
    if ctypes.windll.dwmapi.DwmGetColorizationColor(ctypes.byref(value), ctypes.byref(opaque)) != 0:
        return fallback
    return f"#{value.value & 0xffffff:06X}"


def resolve(data, base):
    if not data:
        return base
    colors = data["colors"]
    for name in PRESETS:
        if colors in (preset(name, True), preset(name, False)):
            if name == "Fold" and not data["sync"] and base:
                return base
            if base:
                colors = preset(name, base["bg"] == "#080F25")
            break
    accent = system_accent(colors["accent"]) if data["sync"] else colors["accent"]
    background = colors["bg"]
    text = readable(colors["text"], background)
    # Keep surfaces in the same contrast range as the background.
    surfaces = {}
    for key in ("card", "inset"):
        surface = colors[key]
        surfaces[key] = surface if ratio(text, surface) >= 4.5 else background
    button = accent if ratio(accent, "#FFFFFF") >= 4.5 else mix(accent, "#000000", .48)
    if ratio(button, "#FFFFFF") < 4.5:
        button = "#155DD6"
    return {**base, **surfaces, "bg": background, "text": text,
            "blue": button, "accent": readable(accent, surfaces["card"]),
            "muted": text, "active": mix(background, accent, .14)
            if ratio(text, mix(background, accent, .14)) >= 4.5 else background,
            "line": mix(background, text, .3), "good": text, "error": text}
