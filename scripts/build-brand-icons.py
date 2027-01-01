"""Rebuild Color Fold at high resolution from the original folder geometry."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageColor
from src.core.icon_generator import ICON_SIZES


OUTPUT = Path(__file__).resolve().parents[1] / "assets/icons/fold"
SIZE = 2048


def curve(start, p1, p2, end):
    points = []
    for i in range(1, 101):
        t = i/100
        u = 1-t
        points.append(tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d
                            for a, b, c, d in zip(start, p1, p2, end)))
    return points


def gradient(size, start, end, stops):
    """Project a smooth gradient onto the artwork's coordinate space."""
    dx, dy = end[0]-start[0], end[1]-start[1]
    length = dx*dx+dy*dy
    axis = Image.new("L", (1, 12288))
    axis.paste(Image.linear_gradient("L").resize((1, 4096)), (0, 4096))
    axis.paste(255, (0, 8192, 1, 12288))
    scale = 320/size
    mask = axis.transform((size, size), Image.Transform.AFFINE,
                          (0, 0, 0, 4095*dx*scale/length, 4095*dy*scale/length,
                           4096-4095*(dx*start[0]+dy*start[1])/length), Image.Resampling.BILINEAR)
    lut = []
    for i in range(256):
        for (low, a), (high, b) in zip(stops, stops[1:]):
            if low <= i/255 <= high:
                amount = (i/255-low)/(high-low)
                lut.append(tuple(round(x+(y-x)*amount) for x, y in zip(ImageColor.getrgb(a), ImageColor.getrgb(b))))
                break
    return Image.merge("RGB", [mask.point(channel) for channel in zip(*lut)])


def fold(size):
    scale = size/320
    def points(coords):
        return [(round(x*scale), round(y*scale)) for x, y in coords]

    back = [(9, 100), (9, 39)] + curve((9, 39), (9, 16), (27, 0), (48, 0))
    back += [(133, 0)] + curve((133, 0), (157, 0), (154, 34), (181, 34))
    back += [(274, 34)] + curve((274, 34), (293, 34), (306, 48), (306, 68)) + [(306, 100)]
    layers = Image.new("RGBA", (size, size))
    mask = Image.new("L", layers.size)
    ImageDraw.Draw(mask).polygon(points(back), fill=255)
    layers.paste(gradient(size, (0, 0), (0, 72), [(0, "#6944FB"), (.5, "#493DFA"), (1, "#263DFA")]), mask=mask)

    front = Image.new("L", layers.size)
    ImageDraw.Draw(front).rounded_rectangle((0, round(59*scale), size-1, round(253*scale)-1),
                                            radius=round(36*scale), fill=255)
    blue = gradient(size, (22, 59), (177, 195), [(0, "#13F2EE"), (.37, "#06D3F9"),
                                                  (.72, "#06ADF9"), (1, "#0877FB")])
    layers.paste(blue, mask=front)
    arc = [(37, 253)] + curve((37, 253), (91, 184), (189, 102), (293, 59))
    wedge = Image.new("L", layers.size)
    ImageDraw.Draw(wedge).polygon(points(arc+[(320, 59), (320, 253)]), fill=255)
    sunset = gradient(size, (166, 137), (287, 255), [(0, "#7C18D6"), (.16, "#CA31C5"),
                   (.36, "#FB46AE"), (.56, "#FC695F"), (.77, "#FF9F0A"), (1, "#FFBE00")])
    layers.paste(sunset, mask=Image.composite(wedge, Image.new("L", layers.size), front))
    return layers.crop((0, 0, size, round(253*scale)))


def outline(size):
    scale = size/320
    draw_width = round(scale*11)
    image = Image.new("RGBA", (size, size))
    pen = ImageDraw.Draw(image)
    ink = "#071337"
    def points(coords):
        return [(round(x*scale), round(y*scale)) for x, y in coords]
    tab = [(60, 99), (60, 89)] + curve((60, 89), (60, 77), (68, 68), (81, 68))
    tab += [(131, 68)] + curve((131, 68), (145, 68), (145, 78), (161, 96))
    pen.line(points(tab), fill=ink, width=draw_width, joint="curve")
    pen.rounded_rectangle(tuple(round(v*scale) for v in (42, 91, 278, 251)), radius=round(29*scale),
                          outline=ink, width=draw_width)
    arc = [(50, 229)] + curve((50, 229), (111, 171), (174, 134), (262, 104))
    pen.line(points(arc), fill=ink, width=draw_width, joint="curve")
    return image


def build():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    symbol = fold(SIZE)
    for name in ("original", "light", "dark", "outline"):
        image = Image.new("RGBA", (SIZE, SIZE))
        if name != "original":
            mask = Image.new("L", image.size)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, SIZE-1, SIZE-1), radius=SIZE//4, fill=255)
            stops = [(0, "#06143C"), (1, "#040D2E")] if name == "dark" else [(0, "#FAFAFF"), (1, "#EDF0FC")]
            image.paste(gradient(SIZE, (0, 0), (0, 320), stops), mask=mask)
        if name == "outline":
            image.alpha_composite(outline(SIZE))
        else:
            edge = SIZE if name == "original" else round(SIZE*.77)
            mark = symbol.resize((edge, round(edge*253/320)), Image.Resampling.LANCZOS)
            image.alpha_composite(mark, ((SIZE-edge)//2, (SIZE-mark.height)//2))
        image.save(OUTPUT/f"{name}.png", optimize=True)
        frames = []
        for edge in ICON_SIZES:
            frame = image.resize((edge, edge), Image.Resampling.LANCZOS)
            frames.append(frame)
        frames[-1].save(OUTPUT/f"{name}.ico", format="ICO", sizes=[frame.size for frame in frames],
                        append_images=frames[:-1])


if __name__ == "__main__":
    build()
