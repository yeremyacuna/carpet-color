"""Render wizard artwork from the approved Color Fold symbol."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw


def main(output):
    root = Path(__file__).resolve().parents[1]
    with Image.open(root / "assets/logos/carpet-color-symbol.png") as source:
        symbol = source.convert("RGBA")
    symbol = symbol.crop(symbol.getchannel("A").point(lambda a: 255 if a > 128 else 0).getbbox())
    for name, size in (("wizard", (328, 628)), ("small", (110, 110))):
        image = Image.new("RGB", size, "#0B1437")
        draw = ImageDraw.Draw(image)
        if name == "wizard":
            for i, color in enumerate(("#3B82F6", "#14B8A6", "#6366F1", "#8B5CF6", "#F472B6", "#F59E0B")):
                y = 405 + i * 48
                draw.polygon([(0, y+132), (328, y), (328, y+48), (0, y+180)], fill=color)
        mark = symbol.copy()
        mark.thumbnail((int(size[0]*.66), int(size[0]*.66)), Image.Resampling.LANCZOS)
        center = 220 if name == "wizard" else size[1]//2
        image.paste(mark, ((size[0]-mark.width)//2, center-mark.height//2), mark)
        image.save(output / f"{name}.bmp")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
