from __future__ import annotations

import ctypes
import os
import re
import struct
import sys
from ctypes import wintypes
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont

from src.core.palette import EMOJI


HEX_COLOR_RE = re.compile(r"#?[0-9a-fA-F]{6}")
ICON_SIZES = (16, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72, 80, 96, 128, 256)


class IconGenerationError(ValueError):
    """The color or source folder icon could not be used."""


def resource_path(relative_path: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2])) / relative_path


def normalize_hex_color(value: str) -> str:
    color = value.strip()
    if not HEX_COLOR_RE.fullmatch(color):
        raise IconGenerationError("Enter a six-digit HEX color, such as #3B82F6.")
    return "#" + color.lstrip("#").upper()


class ShellFileInfo(ctypes.Structure):
    _fields_ = [
        ("icon", wintypes.HICON),
        ("resource_index", ctypes.c_int),
        ("attributes", wintypes.DWORD),
        ("path", wintypes.WCHAR * 260),
        ("file_type", wintypes.WCHAR * 80),
    ]


@lru_cache(maxsize=1)
def _windows_folder_frames() -> dict[int, Image.Image]:
    """Read the installed shell's folder resource without drawing or scaling it."""
    if sys.platform != "win32":
        raise IconGenerationError("The Windows folder icon is only available on Windows.")
    info = ShellFileInfo()
    query = ctypes.windll.shell32.SHGetFileInfoW
    query.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ShellFileInfo),
                      wintypes.UINT, wintypes.UINT)
    query.restype = ctypes.c_size_t
    # Get the generic directory icon location selected by Explorer on this OS.
    if not query("Carpet Color generic directory", 0x10, ctypes.byref(info), ctypes.sizeof(info), 0x1010):
        raise IconGenerationError("Windows did not provide its default folder resource.")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LoadLibraryExW.argtypes = (wintypes.LPCWSTR, wintypes.HANDLE, wintypes.DWORD)
    kernel.LoadLibraryExW.restype = wintypes.HMODULE
    kernel.FreeLibrary.argtypes = (wintypes.HMODULE,)
    kernel.FindResourceW.argtypes = (wintypes.HMODULE, ctypes.c_void_p, ctypes.c_void_p)
    kernel.FindResourceW.restype = wintypes.HRSRC
    kernel.LoadResource.argtypes = (wintypes.HMODULE, wintypes.HRSRC)
    kernel.LoadResource.restype = wintypes.HGLOBAL
    kernel.LockResource.argtypes = (wintypes.HGLOBAL,)
    kernel.LockResource.restype = ctypes.c_void_p
    kernel.SizeofResource.argtypes = (wintypes.HMODULE, wintypes.HRSRC)
    kernel.SizeofResource.restype = wintypes.DWORD

    def read_resource(module, resource_id, resource_type):
        resource = kernel.FindResourceW(module, resource_id, resource_type)
        if not resource:
            raise ctypes.WinError(ctypes.get_last_error())
        data = kernel.LockResource(kernel.LoadResource(module, resource))
        size = kernel.SizeofResource(module, resource)
        if not data or not size:
            raise IconGenerationError("Windows returned an empty folder icon resource.")
        return ctypes.string_at(data, size)

    if info.resource_index >= 0:
        raise IconGenerationError("Windows did not return a resource ID for its default folder.")
    source = Path(info.path)
    candidates = (source, source.parent / "SystemResources" / (source.name + ".mun"),
                  source.parent.parent / "SystemResources" / (source.name + ".mun"))
    for candidate in candidates:
        module = kernel.LoadLibraryExW(str(candidate), None, 0x22)
        if not module:
            continue
        try:
            group = read_resource(module, -info.resource_index, 14)
            frames = {}
            for offset in range(6, len(group), 14):
                width, height, colors, reserved, planes, depth, length, resource_id = struct.unpack_from(
                    "<BBBBHHIH", group, offset
                )
                size = width or 256
                if width != height or size in frames and frames[size][0] >= depth:
                    continue
                bitmap = read_resource(module, resource_id, 3)
                directory = struct.pack("<HHHBBBBHHII", 0, 1, 1, width, height, colors,
                                        reserved, planes, depth, len(bitmap), 22)
                with Image.open(BytesIO(directory + bitmap)) as image:
                    frames[size] = (depth, image.convert("RGBA"))
            if frames:
                return {size: frame for size, (_, frame) in frames.items()}
        except OSError:
            continue
        finally:
            kernel.FreeLibrary(module)
    raise IconGenerationError("The default folder artwork could not be read from Windows.")


class FolderIconGenerator:
    @staticmethod
    def load_base_image(size: int = 256) -> Image.Image:
        frames = _windows_folder_frames()
        if size in frames:
            return frames[size].copy()
        source_size = min((edge for edge in frames if edge > size), default=max(frames))
        return frames[source_size].resize((size, size), Image.Resampling.LANCZOS)

    @staticmethod
    def preview(hex_color: str, emoji: str = "") -> Image.Image:
        return _preview_image(normalize_hex_color(hex_color), emoji).copy()

    @staticmethod
    def generate(hex_color: str, output_path: Path, base_image_path: Path | None = None,
                 scale_percent: int = 100, *, emoji: str = "") -> Path:
        """Render fixed Explorer sizes, with native frames where the shell supplies them."""
        color = normalize_hex_color(hex_color)
        if scale_percent != 100:
            raise IconGenerationError("Folder icons use the original Windows scale.")
        if emoji not in EMOJI:
            raise IconGenerationError("Choose an emoji from the list.")
        frames = []
        if base_image_path is None:
            for size in ICON_SIZES:
                frames.append(_with_emoji(FolderIconGenerator._tint(FolderIconGenerator.load_base_image(size), color), emoji))
        else:
            with Image.open(base_image_path) as source:
                source = source.convert("RGBA")
                for size in ICON_SIZES:
                    content = source.copy()
                    content.thumbnail((size, size), Image.Resampling.LANCZOS)
                    frame = Image.new("RGBA", (size, size))
                    frame.paste(content, ((size - content.width) // 2, (size - content.height) // 2))
                    frames.append(_with_emoji(FolderIconGenerator._tint(frame, color), emoji))
        frames[-1].save(output_path, format="ICO", sizes=[frame.size for frame in frames],
                        append_images=frames[:-1])
        return output_path

    @staticmethod
    def _tint(base: Image.Image, color: str) -> Image.Image:
        red, green, blue, alpha = base.split()
        warmth = ImageChops.subtract(ImageChops.darker(red, green), blue).point(
            lambda v: min(255, max(0, round((v - 4) * 255 / 24)))
        )
        light = base.convert("L")
        channels = []
        for channel in ImageColor.getrgb(color):
            lookup = []
            for value in range(256):
                shade = (value / 255 - 0.75) * 1.3
                lookup.append(round(channel + ((255 - channel) if shade >= 0 else channel) * shade))
            channels.append(light.point(lookup))
        result = Image.composite(Image.merge("RGB", channels), base.convert("RGB"), warmth)
        result.putalpha(alpha)
        return result


@lru_cache(maxsize=24)
def _preview_image(color: str, emoji: str) -> Image.Image:
    return _with_emoji(FolderIconGenerator._tint(FolderIconGenerator.load_base_image(), color), emoji)


def _with_emoji(image: Image.Image, emoji: str) -> Image.Image:
    if not emoji:
        return image
    if emoji not in EMOJI:
        raise IconGenerationError("Choose an emoji from the list.")
    try:
        # Windows' color emoji font uses fixed bitmap strikes on some installations.
        path = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Fonts" / "seguiemj.ttf"
        font = _emoji_font(path)
        stamp = Image.new("RGBA", (192, 192))
        drawing = ImageDraw.Draw(stamp)
        drawing.text((96, 96), emoji, font=font, embedded_color=True, anchor="mm")
        bounds = stamp.getbbox()
        if not bounds:
            raise IconGenerationError("Windows did not render the selected emoji.")
        stamp = stamp.crop(bounds)
        stamp.thumbnail((max(5, image.width * 34 // 100),) * 2, Image.Resampling.LANCZOS)
        overlay = Image.new("RGBA", image.size)
        overlay.paste(stamp, ((image.width - stamp.width) // 2, (image.height - stamp.height) // 2))
        return Image.alpha_composite(image, overlay)
    except (OSError, ValueError) as exc:
        raise IconGenerationError("Windows could not render the selected emoji.") from exc


@lru_cache(maxsize=1)
def _emoji_font(path: Path):
    for size in (109, 96, 64):
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            continue
    raise OSError("Segoe UI Emoji was not available.")
