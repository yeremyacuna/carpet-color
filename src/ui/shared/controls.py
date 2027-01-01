"""DPI-aware drawing primitives for the Color Fold workspace."""

from functools import lru_cache
from tkinter import Canvas, Label

from PIL import Image, ImageColor, ImageDraw, ImageTk

from src.core.appearance import ratio


@lru_cache(maxsize=2)
def check_art(color):
    image = Image.new("RGBA", (96, 96))
    draw = ImageDraw.Draw(image)
    draw.line([(16, 49), (39, 71), (80, 25)], fill=color, width=12, joint="curve")
    for x, y in ((16, 49), (80, 25)):
        draw.ellipse((x-6, y-6, x+6, y+6), fill=color)
    return image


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
        self.switch_states = {}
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
        self.dismiss_hint()
        self.hover = self.down = None
        self.scale = scale
        self.theme = theme
        self.configure(bg=theme["bg"])
        self.delete("all")
        self.actions.clear()
        self.photos.clear()

    def px(self, value):
        return round(value * self.scale)

    def rect(self, x, y, width, height, color, radius=12, border="", tag="", *, fixed_radius=False):
        x, y, w, h, r = map(self.px, (x, y, width, height, radius))
        if not fixed_radius and self.master.appearance_option("square"):
            r = 0
        r = min(r, w // 2, h // 2)
        points = (x+r,y, x+w-r,y, x+w,y, x+w,y+r, x+w,y+h-r, x+w,y+h,
                  x+w-r,y+h, x+r,y+h, x,y+h, x,y+h-r, x,y+r, x,y)
        return self.create_polygon(points, fill=color, outline=border, smooth=bool(r), splinesteps=16,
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

    def check(self, x, y, background, key):
        ink = "#FFFFFF" if ratio(background, "#FFFFFF") >= 4.5 else "#0B1437"
        self.picture(x, y, check_art(ink), 21, tag=key)

    def button(self, key, x, y, w, h, title, command, *, active=False, primary=False, fill=None,
               hint="", icon="", disabled=False, size=14, flat=False):
        t = self.theme
        background = fill or (t["blue"] if primary else t["active"] if active else t["inset"])
        text = t["accent"] if active and not self.master.has_theme() else t["text"]
        if primary:
            text = "#FFFFFF"
        if disabled:
            background, text = t["inset"], t["muted"]
        border = t["accent"] if active or self.focused == key else t["line"]
        if primary:
            border = background
        if self.focused == key:
            border = "#F59E0B"
        if flat:
            background = t["active"] if active else fill or t["card"]
            border = "#F59E0B" if self.focused == key else ""
        shape = self.rect(x, y, w, h, background, 10, border, key)
        if flat and active:
            self.rect(x, y+5, 3, h-10, t["accent"], 2, tag=key)
        if icon:
            self.label(x + (20 if title else w/2), y+h/2, icon, 17, text, anchor="center",
                       tag=key, family="Segoe MDL2 Assets")
        if title:
            self.label(x+w/2+(10 if icon else 0), y+h/2, title, size, text, True, "center", key)
        if not disabled:
            self.actions[key] = (command, shape, background, hint or title)
            if key == self.hover:
                self.paint(key)
        return shape

    def switch(self, key, x, y, checked, command, hint):
        color = self.theme["blue"] if checked else self.theme["inset"]
        border = "#F59E0B" if self.focused == key else self.theme["accent"] if checked else self.theme["muted"]
        shape = self.rect(x, y, 52, 28, color, 14, border, key, fixed_radius=True)
        center = x + (38 if checked else 14)
        knob = self.create_oval(self.px(center-9), self.px(y+5), self.px(center+9), self.px(y+23),
                                fill="#FFFFFF" if checked else self.theme["muted"], outline="", tags=key)
        previous = self.switch_states.get(key, checked)
        self.switch_states[key] = checked
        if previous != checked:
            def slide(amount):
                if self.type(knob):
                    pos = center + (24 if previous else -24)*(1-amount)
                    self.coords(knob, self.px(pos-9), self.px(y+5), self.px(pos+9), self.px(y+23))

            self.master.animate(slide, channel=("switch", key), duration=.22)
        self.actions[key] = (command, shape, color, hint)

    def dismiss_hint(self):
        if hasattr(self, "bubble"):
            self.bubble.place_forget()
            self.master.tooltip = ""

    def show_hint(self, key):
        self.dismiss_hint()
        if key not in self.actions:
            return
        text = self.actions[key][3]
        if not text:
            return
        self.master.tooltip = text
        if not hasattr(self, "bubble"):
            self.bubble = Label(self.master, relief="flat", bd=0)
            self.bubble.bind("<Enter>", lambda event: self.dismiss_hint())
        bubble = self.bubble
        bubble.configure(text=text, bg=self.theme["text"], fg=self.theme["bg"],
                         font=(self.master.family, -self.px(13)), padx=10, pady=6,
                         wraplength=min(self.px(320), self.master.winfo_width()-32))
        x1, y1, x2, y2 = self.bbox(self.actions[key][1])
        left = self.winfo_x()+(x1+x2-bubble.winfo_reqwidth())//2
        left = max(4, min(left, self.master.winfo_width()-bubble.winfo_reqwidth()-4))
        top = self.winfo_y()+y1-int(self.canvasy(0))-bubble.winfo_reqheight()-7
        if top < 0:
            top = self.winfo_y()+y2-int(self.canvasy(0))+7
        bubble.lift()
        self.master.animate(lambda amount: bubble.place(x=left, y=top+self.px(5*(1-amount)))
                            if self.master.tooltip == text else None, channel="hint", duration=.12)

    def paint(self, key):
        if key in self.actions:
            _, shape, color, _ = self.actions[key]
            if key == self.hover:
                color = blend(color, self.theme["accent"], .25 if self.down == key else .12)
            start = self.itemcget(shape, "fill")
            if start != color:
                self.master.animate(lambda amount: self.itemconfigure(shape, fill=blend(start, color, amount))
                                    if self.exists(shape) else None, channel=("hover", self, key), duration=.13)

    def exists(self, shape):
        return bool(self.type(shape))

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
            self.show_hint(key)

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
            self.show_hint(key)
        else:
            self.dismiss_hint()

    def cycle(self, step):
        keys = list(self.actions)
        if keys:
            index = keys.index(self.focused) if self.focused in keys else (-1 if step > 0 else 0)
            self.focus_item(keys[(index + step) % len(keys)])
        return "break"

    def invoke(self, event):
        if self.focused in self.actions:
            self.actions[self.focused][0]()
