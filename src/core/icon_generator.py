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

from PIL import Image, ImageColor, ImageDraw, ImageFont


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


EMOJI = ("", "⭐", "♥", "☀", "☕", "⚡", "♫", "✈", "☘", "⚽")


@lru_cache(maxsize=16)
def _render(color, size, emoji):
    base = FolderIconGenerator.load_base_image(size)
    image = FolderIconGenerator._tint(base, color)
    if emoji:
        if emoji not in EMOJI:
            raise IconGenerationError("Unsupported emoji.")
        font = ImageFont.truetype(str(Path(os.environ["WINDIR"]) / "Fonts/seguiemj.ttf"), max(6, size // 3))
        ImageDraw.Draw(image).text((size / 2, size * .59), emoji, font=font, anchor="mm", fill="#FFFFFF",
                                   stroke_width=max(1, size // 90), stroke_fill="#0B1437")
        image.putalpha(base.getchannel("A"))
    return image


@lru_cache(maxsize=8)
def _ico(color, emoji):
    frames = [_render(color, size, emoji) for size in ICON_SIZES]
    stream = BytesIO()
    frames[-1].save(stream, format="ICO", sizes=[frame.size for frame in frames], append_images=frames[:-1])
    return stream.getvalue()


class FolderIconGenerator:
    @staticmethod
    def load_base_image(size: int = 256) -> Image.Image:
        frames = _windows_folder_frames()
        if size in frames:
            return frames[size].copy()
        source_size = min((edge for edge in frames if edge > size), default=max(frames))
        if source_size < size:
            raise IconGenerationError("The native folder resource is too small.")
        return frames[source_size].resize((size, size), Image.Resampling.LANCZOS)

    @staticmethod
    def preview(hex_color: str, emoji="", size=256) -> Image.Image:
        return _render(normalize_hex_color(hex_color), size, emoji).copy()

    @staticmethod
    def generate(hex_color: str, output_path: Path, base_image_path: Path | None = None,
                 scale_percent: int = 100, *, emoji="") -> Path:
        """Render fixed Explorer sizes, with native frames where the shell supplies them."""
        color = normalize_hex_color(hex_color)
        if scale_percent != 100:
            raise IconGenerationError("Folder icons use the original Windows scale.")
        frames = []
        if base_image_path is None:
            output_path.write_bytes(_ico(color, emoji))
            return output_path
        else:
            with Image.open(base_image_path) as source:
                source = source.convert("RGBA")
                for size in ICON_SIZES:
                    content = source.copy()
                    content.thumbnail((size, size), Image.Resampling.LANCZOS)
                    frame = Image.new("RGBA", (size, size))
                    frame.paste(content, ((size - content.width) // 2, (size - content.height) // 2))
                    frames.append(FolderIconGenerator._tint(frame, color))
        frames[-1].save(output_path, format="ICO", sizes=[frame.size for frame in frames],
                        append_images=frames[:-1])
        return output_path

    @staticmethod
    def _tint(base: Image.Image, color: str) -> Image.Image:
        target = ImageColor.getrgb(color)
        pixels = []
        for red, green, blue, alpha in base.getdata():
            # Keep neutral paper and retain the antialiasing mask byte for byte.
            warmth = max(0.0, min(1.0, (min(red - blue, green - blue) - 4) / 24))
            light = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255
            shade = (light - 0.75) * 1.3
            tint = [channel + (255 - channel) * shade if shade >= 0 else channel * (1 + shade)
                    for channel in target]
            rgb = [round(original + (mapped - original) * warmth)
                   for original, mapped in zip((red, green, blue), tint)]
            pixels.append((*rgb, alpha))
        image = Image.new("RGBA", base.size)
        image.putdata(pixels)
        return image
