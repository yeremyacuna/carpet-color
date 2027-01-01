"""Draw the original monochrome folder marks on a shared 100-unit grid."""

import math
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1] / "dist" / "legacy-symbols"


def draw_symbol(name):
    image = Image.new("RGBA", (400, 400))
    draw = ImageDraw.Draw(image)
    ink = "white"

    def points(coords):
        return [(round(x*4), round(y*4)) for x, y in coords]

    def circle(x, y, r, solid=True):
        draw.ellipse((4*(x-r), 4*(y-r), 4*(x+r), 4*(y+r)), fill=ink if solid else None,
                     outline=ink, width=32)

    def line(coords):
        draw.line(points(coords), fill=ink, width=32, joint="curve")

    def polygon(coords):
        draw.polygon(points(coords), fill=ink)

    if name == "star":
        polygon([(50+r*math.sin(i*math.pi/5), 50-r*math.cos(i*math.pi/5))
                 for i in range(10) for r in [46 if i % 2 == 0 else 22]])
    elif name == "heart":
        circle(31, 35, 23)
        circle(69, 35, 23)
        polygon([(10, 44), (50, 88), (90, 44), (50, 27)])
    elif name == "ring":
        circle(50, 50, 36, False)
    elif name == "planet":
        circle(50, 50, 29)
        orbit = Image.new("RGBA", image.size)
        ImageDraw.Draw(orbit).ellipse((12, 150, 388, 250), outline=ink, width=24)
        image.alpha_composite(orbit.rotate(30, resample=Image.Resampling.BICUBIC))
    elif name == "bolt":
        polygon([(57, 4), (17, 58), (46, 58), (40, 96), (84, 38), (55, 38)])
    elif name == "music":
        circle(26, 76, 15)
        circle(72, 65, 15)
        polygon([(33, 22), (87, 9), (87, 64), (79, 64), (79, 29), (41, 38), (41, 76), (33, 76)])
    elif name == "plane":
        polygon([(50, 3), (57, 12), (57, 37), (94, 60), (94, 72), (57, 58),
                 (57, 78), (69, 87), (69, 94), (50, 88), (31, 94), (31, 87), (43, 78),
                 (43, 58), (6, 72), (6, 60), (43, 37), (43, 12)])
    elif name == "plant":
        line([(50, 92), (50, 44)])
        draw.ellipse((38, 94, 202, 250), fill=ink)
        draw.ellipse((198, 36, 360, 194), fill=ink)
        line([(50, 61), (73, 29)])
    elif name == "football":
        circle(50, 50, 39, False)
        vertices = [(50+16*math.sin(i*2*math.pi/5), 50-16*math.cos(i*2*math.pi/5)) for i in range(5)]
        polygon(vertices)
        for x, y in vertices:
            line([(x, y), (50+(x-50)*2.3, 50+(y-50)*2.3)])
    else:
        raise ValueError(name)
    return image.resize((128, 128), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    for key in ("star", "heart", "ring", "planet", "bolt", "music", "plane", "plant", "football"):
        draw_symbol(key).save(ROOT / f"{key}.png", optimize=True)
