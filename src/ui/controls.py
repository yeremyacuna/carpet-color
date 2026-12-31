"""DPI-aware drawing primitives for the Color Fold workspace."""

from functools import lru_cache
from tkinter import Canvas

from PIL import Image, ImageColor, ImageTk


@lru_cache(maxsize=1)
def spectrum():
    image = Image.new("HSV", (256, 256))
    image.putdata([(hue, 255 - row, 255) for row in range(256) for hue in range(256)])
    return image.convert("RGB")


def blend(first, second, amount):
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * amount)
                                  for a, b in zip(ImageColor.getrgb(first), ImageColor.getrgb(second)))


class Surface(Canvas):
    def __init__(self, parent):
        super().__init__(parent, highlightthickness=0, takefocus=True)
        self.scale = 1
        self.actions = {}
        self.photos = []
        self.hover = self.down = self.focused = None
        self.bind("<Motion>", self.motion)
        self.bind("<Leave>", lambda event: self.highlight(None))
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<ButtonRelease-1>", self.release)
        self.bind("<Tab>", lambda event: self.cycle(1))
        self.bind("<Shift-Tab>", lambda event: self.cycle(-1))
        self.bind("<Return>", self.invoke)
        self.bind("<space>", self.invoke)
        self.bind("<FocusOut>", lambda event: self.focus_item(None))

    def reset(self, scale, theme):
        self.scale = scale
        self.theme = theme
        self.configure(bg=theme["bg"])
        self.delete("all")
        self.actions.clear()
        self.photos.clear()

    def px(self, value):
        return round(value * self.scale)

    def rect(self, x, y, width, height, color, radius=12, border="", tag=""):
        x, y, w, h, r = map(self.px, (x, y, width, height, radius))
        r = min(r, w // 2, h // 2)
        points = (x+r,y, x+w-r,y, x+w,y, x+w,y+r, x+w,y+h-r, x+w,y+h,
                  x+w-r,y+h, x+r,y+h, x,y+h, x,y+h-r, x,y+r, x,y)
        return self.create_polygon(points, fill=color, outline=border, smooth=True, splinesteps=16,
                                   width=max(1, self.px(1)), tags=tag)

    def label(self, x, y, text, size=14, color=None, bold=False, anchor="w", tag="", width=0, family=None):
        return self.create_text(self.px(x), self.px(y), text=text, anchor=anchor, tags=tag,
                                font=(family or self.master.family, -self.px(size), "bold" if bold else "normal"),
                                fill=color or self.theme["text"], width=self.px(width))

    def picture(self, x, y, image, width, height=None, tag=""):
        size = self.px(width), self.px(height or width)
        photo = ImageTk.PhotoImage(image.resize(size, Image.Resampling.LANCZOS))
        self.photos.append(photo)
        self.create_image(self.px(x), self.px(y), image=photo, tags=tag)

    def button(self, key, x, y, w, h, title, command, *, active=False, primary=False, fill=None,
               hint="", icon="", disabled=False, size=14):
        t = self.theme
        background = fill or (t["blue"] if primary else t["active"] if active else t["inset"])
        text = "#FFFFFF" if primary else t["accent"] if active else t["text"]
        if disabled:
            background, text = t["inset"], t["muted"]
        border = t["accent"] if active or self.focused == key else t["line"]
        if primary:
            border = background
        if self.focused == key:
            border = "#F59E0B"
        shape = self.rect(x, y, w, h, background, 10, border, key)
        if icon:
            self.label(x + (20 if title else w/2), y+h/2, icon, 17, text, anchor="center",
                       tag=key, family="Segoe MDL2 Assets")
        if title:
            self.label(x+w/2+(10 if icon else 0), y+h/2, title, size, text, True, "center", key)
        if not disabled:
            self.actions[key] = (command, shape, background, hint or title)
            if key == self.hover:
                self.paint(key)

    def paint(self, key):
        if key in self.actions:
            _, shape, color, _ = self.actions[key]
            if key == self.hover:
                color = blend(color, self.theme["accent"], .25 if self.down == key else .12)
            self.itemconfigure(shape, fill=color)

    def at(self, event):
        for item in reversed(self.find_overlapping(event.x, self.canvasy(event.y), event.x, self.canvasy(event.y))):
            for tag in self.gettags(item):
                if tag in self.actions:
                    return tag
        return None

    def highlight(self, key):
        if key != self.hover:
            old, self.hover = self.hover, key
            self.paint(old)
            self.paint(key)
            self.configure(cursor="hand2" if key else "")
            self.master.tip(self.actions[key][3] if key else "")

    def motion(self, event):
        self.highlight(self.at(event))

    def press(self, event):
        self.focus_set()
        self.down = self.at(event)
        self.focus_item(self.down)
        self.paint(self.down)

    def release(self, event):
        key, self.down = self.down, None
        self.paint(key)
        if key and key == self.at(event):
            self.actions[key][0]()

    def focus_item(self, key):
        old, self.focused = self.focused, key
        if old in self.actions:
            self.itemconfigure(self.actions[old][1], width=1)
        if key in self.actions:
            shape = self.actions[key][1]
            self.itemconfigure(shape, outline="#F59E0B", width=2)
            _, top, _, bottom = self.bbox(shape)
            offset = self.canvasy(0)
            height = self.winfo_height()
            if top < offset or bottom > offset + height:
                self.yview_moveto(max(0, top - 8) / max(1, self.bbox("all")[3]))
            self.master.tip(self.actions[key][3])

    def cycle(self, step):
        keys = list(self.actions)
        if keys:
            index = keys.index(self.focused) if self.focused in keys else (-1 if step > 0 else 0)
            self.focus_item(keys[(index + step) % len(keys)])
        return "break"

    def invoke(self, event):
        if self.focused in self.actions:
            self.actions[self.focused][0]()
