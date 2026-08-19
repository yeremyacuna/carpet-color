from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageColor, ImageEnhance


HEX_COLOR_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")
ICON_SIZES = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
BASE_FOLDER_ASSETS = ("assets/icons/base_folder.png", "assets/base_folder.png")


class IconGenerationError(RuntimeError):
    """Raised when a colored folder icon cannot be generated."""


def resource_path(relative_path: str) -> Path:
    """Resolve paths when running from source or a PyInstaller bundle."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base_path / relative_path


def first_existing_resource(*relative_paths: str) -> Path:
    """Return the first bundled resource that exists, or the preferred path."""
    for relative_path in relative_paths:
        candidate = resource_path(relative_path)
        if candidate.exists():
            return candidate
    return resource_path(relative_paths[0])


def normalize_hex_color(value: str) -> str:
    color = value.strip()
    if not HEX_COLOR_RE.fullmatch(color):
        raise IconGenerationError("El color debe tener formato HEX, por ejemplo #4F7CFF.")
    return color.upper() if color.startswith("#") else f"#{color.upper()}"


class FolderIconGenerator:
    """Creates Windows .ico files from the base folder PNG."""

    @staticmethod
    def generate(hex_color: str, output_path: Path, base_image_path: Path | None = None) -> Path:
        color = normalize_hex_color(hex_color)
        base_path = base_image_path or first_existing_resource(*BASE_FOLDER_ASSETS)

        if not base_path.exists():
            raise IconGenerationError(f"No se encontró el asset base: {base_path}")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with Image.open(base_path).convert("RGBA") as base_image:
                icon_image = FolderIconGenerator._tint(base_image, color)
                FolderIconGenerator._save_atomic(icon_image, output_path)
        except IconGenerationError:
            raise
        except Exception as exc:
            raise IconGenerationError(f"No se pudo generar el icono: {exc}") from exc

        return output_path

    @staticmethod
    def load_base_image() -> Image.Image:
        base_path = first_existing_resource(*BASE_FOLDER_ASSETS)
        if not base_path.exists():
            raise IconGenerationError(f"No se encontró el asset base: {base_path}")
        return Image.open(base_path).convert("RGBA")

    @staticmethod
    def _tint(base_image: Image.Image, hex_color: str) -> Image.Image:
        target_rgb = ImageColor.getrgb(hex_color)
        alpha = base_image.getchannel("A")
        grayscale = base_image.convert("L")
        color_layer = Image.new("RGBA", base_image.size, (*target_rgb, 255))

        shading = ImageEnhance.Contrast(grayscale).enhance(1.08)
        tinted_rgb = Image.composite(
            ImageEnhance.Brightness(color_layer).enhance(1.22),
            ImageEnhance.Brightness(color_layer).enhance(0.62),
            shading,
        )
        tinted_rgb.putalpha(alpha)
        return tinted_rgb.resize((256, 256), Image.Resampling.LANCZOS)

    @staticmethod
    def _save_atomic(image: Image.Image, output_path: Path) -> None:
        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=".carpet-color-", suffix=".ico", dir=output_path.parent, delete=False
            ) as temp_file:
                temp_name = Path(temp_file.name)

            image.save(temp_name, format="ICO", sizes=ICON_SIZES)
            temp_name.replace(output_path)
        except Exception as exc:
            raise IconGenerationError(f"No se pudo guardar el icono: {exc}") from exc
        finally:
            if temp_name and temp_name.exists() and temp_name != output_path:
                temp_name.unlink(missing_ok=True)
