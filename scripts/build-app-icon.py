from __future__ import annotations

from pathlib import Path

from PIL import Image


SIZES = (16, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72, 80, 96, 128, 256)
ASSETS = Path(__file__).resolve().parents[1] / "assets"


def main():
    with Image.open(ASSETS / "logos" / "carpet-color-symbol.png") as approved:
        symbol = approved.convert("RGBA")
    # Ignore low-alpha pixels outside the mark when calculating its visible extent.
    left, top, right, bottom = symbol.getchannel("A").point(lambda alpha: 255 if alpha >= 128 else 0).getbbox()
    symbol = symbol.crop((left - 4, top - 4, right + 4, bottom + 4))

    frames = []
    for size in SIZES:
        padding = round(size * 0.022)
        mark = symbol.copy()
        mark.thumbnail((size - 2 * padding,) * 2, Image.Resampling.LANCZOS)
        frame = Image.new("RGBA", (size, size))
        frame.paste(mark, ((size - mark.width) // 2, (size - mark.height) // 2))
        frames.append(frame)

    frames[-1].save(ASSETS / "icons" / "carpet-color.ico", format="ICO",
                    sizes=[frame.size for frame in frames], append_images=frames[:-1])


if __name__ == "__main__":
    main()
