from __future__ import annotations

import colorsys
import ctypes
import os
import time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tkinter import filedialog, font, messagebox, simpledialog

import customtkinter as ctk
from PIL import Image, ImageEnhance
from tkinterdnd2 import DND_FILES, TkinterDnD

from src import __version__
from src.core import integration, menu
from src.core.app_state import AppState, SCALE_OPTIONS
from src.core.folder_manager import FolderManager as F
from src.core.icon_generator import EMOJI, FolderIconGenerator, normalize_hex_color, resource_path
from src.core.palette import PALETTE
from src.core.windows_files import identity
from src.ui.controls import Surface, blend, spectrum


LIGHT = dict(bg="#F2F5FC", card="#FFFFFF", inset="#F8FAFC", line="#D8DFED", text="#0B1437",
             muted="#50617E", blue="#155DD6", accent="#205DCD", active="#E3EDFF",
             good="#08773B", error="#AA2246")
DARK = dict(bg="#080F25", card="#111D3B", inset="#192849", line="#32446A", text="#F8FAFC",
            muted="#B7C6E4", blue="#2064D9", accent="#86B8FF", active="#203C6A",
            good="#75E5BF", error="#FF9FB7")
PAGES = (("Dashboard", "Inicio", "\ue80f"), ("Favorites", "Favoritos", "\ue734"),
         ("Recents", "Recientes", "\ue81c"), ("Settings", "Ajustes", "\ue713"))


class MainWindow(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self, state_path=None):
        self.app_state = AppState(state_path)
        self.settings = self.app_state.settings
        ctk.set_appearance_mode(self.settings.appearance_mode)
        super().__init__()
        self.family = "Segoe UI Variable" if "Segoe UI Variable" in font.families(self) else "Segoe UI"
        self.title("Carpet Color")
        self.iconbitmap(str(resource_path("assets/icons/carpet-color.ico")))
        self.geometry("1150x720")
        self.minsize(360, 420)
        self.brand = Image.open(resource_path("assets/logos/carpet-color-symbol.png")).convert("RGBA")
        self.brand = self.brand.crop(self.brand.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox())
        self.nav, self.body, self.footer = (Surface(self) for _ in range(3))
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.body.grid(row=0, column=1, sticky="nsew")
        self.bar = ctk.CTkScrollbar(self, command=self.body.yview, width=12,
                                    button_color=("#B3C2DD", "#465D87"))
        self.body.configure(yscrollcommand=self.scrollbar)
        self.footer.grid(row=1, column=1, sticky="ew")
        self.page = 0
        self.folders = {}
        self.results = {}
        self.undo = []
        self.busy = False
        self.cancelled = False
        self.emoji = ""
        self.color = self.app_state.recent_colors[0] if self.app_state.recent_colors else "#3B82F6"
        self.valid = True
        self.status = self.tooltip = ""
        self.tone = "muted"
        self.drag = False
        self.preview = None
        self.render = None
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.animations = {}
        self.last_progress = 0
        self.frame = 0
        self.compact = None
        self.rail = 72 if self.settings.collapsed else 200
        self.fields = [tk.Entry(self.body, relief="flat", justify="center", highlightthickness=1)
                       for _ in range(4)]
        for field in self.fields:
            field.bind("<KeyRelease>", self.edit)
            field.bind("<Return>", lambda event: self.select(self.color) if self.valid else None)
            field.bind("<FocusIn>", self.scroll_to_field)
        self.select(self.color)
        self.body.bind("<Configure>", self.layout)
        self.bind("<Configure>", self.layout)
        self.bind("<Control-plus>", lambda event: self.zoom(1))
        self.bind("<Control-equal>", lambda event: self.zoom(1))
        self.bind("<Control-minus>", lambda event: self.zoom(-1))
        self.bind("<Control-0>", lambda event: self.set_scale("100%"))
        self.bind("<Control-KP_Add>", lambda event: self.zoom(1))
        self.bind("<Control-KP_Subtract>", lambda event: self.zoom(-1))
        self.bind("<Control-MouseWheel>", lambda event: self.zoom(1 if event.delta > 0 else -1))
        self.bind("<MouseWheel>", self.scroll)
        self.bind("<F11>", lambda event: self.attributes("-fullscreen", not self.attributes("-fullscreen")))
        self.bind("<Escape>", lambda event: self.attributes("-fullscreen", False))
        self.bind("<Control-z>", lambda event: self.run("undo") if self.undo and not self.busy
                  and event.widget not in self.fields else None)
        self.bind("<Control-o>", lambda event: self.browse() if not self.busy else None)
        for index in range(4):
            self.bind(f"<Alt-Key-{index+1}>", lambda event, i=index: self.navigate(i))
        self.body.bind("<B1-Motion>", self.pick)
        self.body.bind("<Motion>", self.drop_hover, add="+")
        self.body.bind("<Leave>", lambda event: self.drop_hover(None), add="+")
        self.body.bind("<Button-1>", self.pick, add="+")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.dnd_available = False
        try:
            self.TkdndVersion = TkinterDnD._require(self)
            self.dnd_available = True
            self.body.drop_target_register(DND_FILES)
            self.body.dnd_bind("<<DropEnter>>", self.enter)
            self.body.dnd_bind("<<DropLeave>>", self.leave)
            self.body.dnd_bind("<<Drop>>", self.drop)
        except (RuntimeError, tk.TclError):
            pass
        self.after_idle(self.draw)
        self.after_idle(self.animate_heading)
        self.after(100, self.monitor)

    def tr(self, en, es):
        return es if self.settings.language == "es" else en

    def close(self):
        if self.busy:
            self.cancelled = True
            self.notify(self.tr("Finishing current folder…", "Finalizando carpeta…"))
            return
        for job in self.tk.call('after', 'info'):
            self.after_cancel(job)
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.destroy()

    def monitor(self):
        if self.theme != self.palette():
            self.draw()
        self.after(400, self.monitor)

    def palette(self):
        return DARK if ctk.get_appearance_mode() == "Dark" else LIGHT

    def layout(self, event):
        if event.widget in (self, self.body) and not self.frame:
            self.frame = self.after(16, self.draw)

    def scrollbar(self, start, end):
        self.bar.set(start, end)
        if float(start) == 0 and float(end) == 1:
            self.bar.grid_remove()
        else:
            self.bar.grid(row=0, column=2, sticky="ns")

    def scroll(self, event):
        if not event.state & 4:
            self.body.yview_scroll(-int(event.delta / 120) * 3, "units")
        return "break"

    def zoom(self, step):
        index = SCALE_OPTIONS.index(self.settings.ui_scale)
        self.set_scale(SCALE_OPTIONS[max(0, min(len(SCALE_OPTIONS)-1, index+step))])
        return "break"

    def set_scale(self, value):
        self.settings.ui_scale = value
        self.save()
        self.draw()
        return "break"

    def save(self):
        try:
            self.app_state.save()
        except OSError:
            self.notify(self.tr("Could not save preferences.", "No se pudieron guardar los ajustes."), "error")

    def navigate(self, index):
        if self.busy:
            return
        self.page = index
        self.drag = False
        self.body.yview_moveto(0)
        self.body.focused = None
        self.status = self.tooltip = ""
        self.draw()
        self.animate_heading()

    def animate_heading(self):
        item = self.heading_item
        start, end = self.theme["accent"], self.theme["text"]
        self.animate(lambda t: self.body.itemconfigure(item, fill=blend(start, end, t)), channel="heading")

    def tip(self, value):
        self.tooltip = value
        self.draw_footer()

    def notify(self, message, tone="muted"):
        self.status, self.tone = message, tone
        self.tooltip = ""
        self.draw_footer()
        if message and tone in ("good", "error") and hasattr(self, "theme"):
            item = self.footer.find_withtag("status")[0]
            x, y = self.footer.coords(item)
            self.animate(lambda t: self.footer.coords(item, x, y + self.footer.px(5*(1-t))),
                         channel="status")

    def draw_footer(self):
        if not hasattr(self, "theme"):
            return
        f = self.footer
        f.reset(self.scale, self.theme)
        f.configure(height=f.px(42))
        w = f.winfo_width() / self.scale
        text = self.tooltip or self.status or self.tr("Ctrl + / −   Zoom     ·     Ctrl + O   Browse",
                                                     "Ctrl + / −   Zoom     ·     Ctrl + O   Buscar")
        f.label(16, 21, text, 13, self.theme["muted" if self.tooltip else self.tone],
                width=max(100, w-32), tag="status")

    def draw(self):
        if self.frame:
            self.after_cancel(self.frame)
        self.frame = 0
        self.scale = self._get_window_scaling() * int(self.settings.ui_scale[:-1]) / 100
        self.theme = self.palette()
        width = self.winfo_width() / self.scale
        self.compact = width < 760
        self.draw_nav(width)
        self.draw_footer()
        b = self.body
        b.reset(self.scale, self.theme)
        self.picker = None
        w = max(250, width - (0 if self.compact else self.rail) - 12)
        self.margin = 12 if self.compact else 24
        self.content = min(1120, w - 2*self.margin)
        self.left = (w-self.content)/2
        self.heading = self.tr("About", "Acerca de") if self.page == 4 else self.tr(*PAGES[self.page][:2])
        self.heading_item = b.label(self.left, 38, self.heading, 26, bold=True)
        if self.page == 0:
            bottom = self.dashboard()
        elif self.page == 3:
            bottom = self.preferences()
        elif self.page == 4:
            bottom = self.about()
        else:
            bottom = self.library()
        b.configure(scrollregion=(0, 0, b.px(w), b.px(bottom+16)), yscrollincrement=b.px(18))

    def draw_nav(self, width):
        n = self.nav
        n.reset(self.scale, self.theme)
        n.grid_forget()
        if self.compact:
            n.configure(height=n.px(62), width=1)
            n.grid(row=2, column=0, columnspan=3, sticky="ew")
        else:
            n.configure(width=n.px(self.rail), height=1)
            n.grid(row=0, column=0, rowspan=2, sticky="ns")
            n.create_rectangle(0, 0, n.px(self.rail), self.winfo_height(), fill=self.theme["card"], width=0)
            n.picture(36, 38, self.brand, 42, 34)
            if self.rail > 164:
                n.label(67, 38, "Carpet Color", 18, bold=True)
            n.button("toggle", 14, 86, self.rail-28, 36, "", self.toggle, icon="\ue700",
                     hint=self.tr("Toggle sidebar", "Plegar o desplegar"))
        for index, (en, es, icon) in enumerate(PAGES):
            title = self.tr(en, es)
            if self.compact:
                w = width/4
                n.button(f"nav{index}", w*index+3, 4, w-6, 54, "", lambda i=index: self.navigate(i),
                         active=index == min(self.page, 3), hint=title)
                n.label(w*(index+.5), 21, icon, 17, anchor="center", family="Segoe MDL2 Assets",
                        tag=f"nav{index}")
                n.label(w*(index+.5), 43, title, 11, anchor="center", tag=f"nav{index}")
            else:
                n.button(f"nav{index}", 12, 140+index*56, self.rail-24, 46,
                         title if self.rail > 164 else "", lambda i=index: self.navigate(i),
                         active=index == min(self.page, 3), icon=icon, hint=title)

    def toggle(self):
        self.settings.collapsed = not self.settings.collapsed
        self.save()
        start, goal = self.rail, 72 if self.settings.collapsed else 200
        self.animate(lambda t: self.resize_rail(round(start + (goal-start)*t)), channel="rail")

    def resize_rail(self, value):
        self.rail = value
        self.draw()

    def animate(self, update, *, channel="preview", duration=.16):
        if channel in self.animations:
            self.after_cancel(self.animations.pop(channel))
        enabled = ctypes.c_int()
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)
        if self.settings.reduced_motion or not enabled.value:
            update(1)
            return
        start = time.perf_counter()

        def tick():
            progress = min(1, (time.perf_counter()-start)/duration)
            update(1-(1-progress)**3)
            if progress < 1:
                self.animations[channel] = self.after(16, tick)
            else:
                self.animations.pop(channel, None)

        tick()

    def dashboard(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        wide = w >= 710
        left = round(w*.41) if wide else w
        y = 74
        short = not wide and b.winfo_height()/self.scale < 360
        h = 520 if wide else 282 if short else 330
        b.rect(x, y, left, h, t["card"], 20, t["line"])
        pad = 16
        inner = left-2*pad
        a = x+pad
        b.label(a, y+30, self.tr("Folders", "Carpetas"), 18, bold=True)
        b.button("browse", a+inner-106, y+12, 106, 36, self.tr("Browse", "Buscar"), self.browse,
                 disabled=self.busy, icon="\ue8e5")
        drop_h = 241 if wide else 82 if short else 110
        self.drop_area = (a, y+62, inner, drop_h)
        self.drop_shape = b.rect(*self.drop_area, t["active"] if self.drag else t["inset"], 16,
                                 t["accent"] if self.drag else t["line"])
        mid = a+inner/2
        if self.preview:
            b.picture(mid, y+62+drop_h*.42, self.preview, 142 if wide else 58 if short else 76, tag="preview")
        title = self.tr("Select folders", "Elige carpetas")
        if self.dnd_available and self.settings.enable_drag_drop:
            title = self.tr("Drop folders here", "Suelta carpetas aquí")
        if self.drag:
            title = self.tr("Release to select", "Suelta para seleccionar")
        elif self.folders:
            title = self.tr(f"{len(self.folders)} selected", f"{len(self.folders)} seleccionadas")
            if len(self.folders) == 1:
                title = next(iter(self.folders)).name
                if len(title) > int(inner/9):
                    title = title[:int(inner/9)-1] + "…"
        b.label(mid, y+62+drop_h-20, title, 14, t["accent"], True, "center")
        line = y+drop_h+76
        b.button("apply", a, line, inner, 44, self.tr("Apply color", "Aplicar color"),
                 lambda: self.run("apply"), primary=True, disabled=not self.folders or self.busy or not self.valid)
        line += 54
        half = (inner-8)/2
        b.button("restore", a, line, half, 38, self.tr("Restore", "Restaurar"), lambda: self.run("restore"),
                 disabled=self.busy or not self.folders)
        b.button("undo", a+half+8, line, half, 38, self.tr("Undo", "Deshacer"), lambda: self.run("undo"),
                 disabled=self.busy or not self.undo)
        if wide and not self.busy:
            b.label(a, line+78, self.tr("Selected color", "Color elegido"), 14, t["muted"])
            b.label(a+inner, line+78, self.color, 15, bold=True, anchor="e")
            b.rect(a, line+100, inner, 12, self.color, 6, t["line"])
        if self.busy:
            b.button("cancel", a, line+44, inner, 32, self.tr("Cancel", "Cancelar"), self.cancel)
            if wide:
                b.rect(a, line+96, inner, 6, t["line"], 3)
                progress = len(self.results) / max(1, self.total)
                indicator = b.create_rectangle(b.px(a), b.px(line+96), b.px(a), b.px(line+102),
                                               fill=t["accent"], width=0)
                start = self.last_progress
                self.last_progress = progress

                def fill(amount):
                    fraction = start + (progress-start)*amount
                    b.coords(indicator, b.px(a), b.px(line+96), b.px(a+inner*fraction), b.px(line+102))

                if progress:
                    self.animate(fill, channel="progress")
        elif not wide and not short:
            b.label(a, line+66, self.tr("Selected", "Elegido")+"   "+self.color, 13, t["muted"])
        right = x+left+16 if wide else x
        top = y if wide else y+h+14
        self.colors(right, top, w-left-16 if wide else w)
        bottom = top+520
        if self.folders or self.results:
            bottom = self.selection(bottom+14)
        return bottom

    def colors(self, x, y, w):
        b, t = self.body, self.theme
        b.rect(x, y, w, 520, t["card"], 20, t["line"])
        x += 16
        w -= 32
        b.label(x, y+30, self.tr("Color palette", "Paleta de color"), 18, bold=True)
        b.button("favorite", x+w-104, y+12, 104, 36, self.tr("Save", "Guardar"), self.favorite,
                 icon="\ue734", disabled=not self.valid)
        cols = 10 if w >= 340 else 6
        cell = w/cols
        for i, (en, es, color) in enumerate(PALETTE):
            a, line = x+cell*(i%cols), y+61+(i//cols)*32
            key = f"color{i}"
            b.button(key, a+3, line, cell-6, 27, "", lambda c=color: self.select(c), fill=color,
                     active=color == self.color, hint=self.tr(en, es)+"  "+color)
            if color == self.color:
                b.label(a+cell/2, line+13, "✓", 16, "#FFFFFF" if sum(bytes.fromhex(color[1:])) < 415
                        else "#0B1437", True, "center", key)
        top = y+66+32*(30//cols)
        selected = next((self.tr(en, es) for en, es, value in PALETTE if value == self.color),
                        self.app_state.favorites.get(self.color, self.tr("Custom", "Personalizado")))
        b.label(x, top+12, selected[:max(12, int(w/10))], 14, t["muted"], True)
        top += 34
        height = 148 if cols == 10 else 84
        self.picker = (x, top, w, height)
        hue, sat, value = self.hsv
        b.picture(x+w/2, top+height/2, ImageEnhance.Brightness(spectrum()).enhance(value), w, height)
        cx, cy = b.px(x+w*hue), b.px(top+height*(1-sat))
        r = b.px(6)
        b.create_oval(cx-r, cy-r, cx+r, cy+r, outline="white", width=3)
        self.marker = b.create_oval(cx-r-2, cy-r-2, cx+r+2, cy+r+2, outline="#0B1437")
        top += height + 14
        gradient = Image.new("RGB", (256, 1))
        gradient.putdata([tuple(round(v*255) for v in colorsys.hsv_to_rgb(hue, sat, i/255)) for i in range(256)])
        b.picture(x+w/2, top+9, gradient, w, 18)
        b.rect(x+value*w-4, top-2, 8, 22, "#FFFFFF", 4, "#0B1437")
        self.brightness = top
        top += 43
        widths = [w*.36, w*.21, w*.21, w*.21]
        a = x
        for field, name, size in zip(self.fields, ("HEX", "R", "G", "B"), widths):
            b.label(a+size/2, top, name, 12, t["muted"], anchor="center")
            field.configure(bg=t["inset"], fg=t["text"], insertbackground=t["text"],
                            highlightcolor=t["accent"], highlightbackground=t["line"] if self.valid else t["error"],
                            font=(self.family, -b.px(14)))
            b.create_window(b.px(a+size/2), b.px(top+26), window=field, width=b.px(size-6), height=b.px(32))
            a += size
        b.label(x, y+453, self.tr("Optional emoji", "Emoji opcional"), 13, t["muted"])
        for i, symbol in enumerate(EMOJI):
            b.button(f"emoji{i}", x+i*w/10, y+469, w/10-3, 33, symbol or "×",
                     lambda mark=symbol: self.set_emoji(mark), active=symbol == self.emoji,
                     hint=symbol or self.tr("Remove emoji", "Quitar emoji"))

    def pick(self, event):
        if not self.picker:
            return
        x, y, w, h = self.picker
        px, py = event.x/self.scale, self.body.canvasy(event.y)/self.scale
        if not x <= px <= x+w:
            return
        hue, sat, value = self.hsv
        if y <= py <= y+h:
            hue, sat = (px-x)/w, 1-(py-y)/h
        elif self.brightness-4 <= py <= self.brightness+24:
            value = (px-x)/w
        else:
            return
        self.select("#%02X%02X%02X" % tuple(round(v*255) for v in colorsys.hsv_to_rgb(hue, sat, value)),
                    (hue, sat, value))

    def scroll_to_field(self, event):
        b = self.body
        offset = b.canvasy(0)
        top = event.widget.winfo_y() + offset
        bottom = top + event.widget.winfo_height()
        if top < offset or bottom > offset + b.winfo_height():
            b.yview_moveto(max(0, top - b.px(60)) / float(b.cget("scrollregion").split()[-1]))

    def edit(self, event):
        if event.keysym in ("Tab", "Return", "Left", "Right", "Shift_L", "Control_L") or event.state & 4:
            return
        try:
            if event.widget == self.fields[0]:
                color = normalize_hex_color(event.widget.get())
            else:
                values = [field.get() for field in self.fields[1:]]
                if not all(v.isascii() and v.isdigit() and len(v) <= 3 and int(v) <= 255 for v in values):
                    raise ValueError
                color = "#%02X%02X%02X" % tuple(map(int, values))
            self.select(color, source=event.widget)
        except ValueError:
            self.valid = False
            self.notify(self.tr("Use six HEX digits or RGB values from 0 to 255.",
                                "Usa seis dígitos HEX o valores RGB de 0 a 255."), "error")
            self.draw()

    def select(self, color, hsv=None, source=None):
        self.valid, self.color = True, color
        rgb = bytes.fromhex(color[1:])
        self.hsv = hsv or colorsys.rgb_to_hsv(*(v/255 for v in rgb))
        for field, value in zip(self.fields, (color, *map(str, rgb))):
            if field != source:
                field.delete(0, "end")
                field.insert(0, value)
        self.notify("")
        self.preview_request()
        if hasattr(self, "theme"):
            self.draw()
            if self.page == 0 and hsv is None:
                item = self.marker
                x1, y1, x2, y2 = self.body.coords(item)

                def ring(amount):
                    pad = self.body.px(5 * (1-amount))
                    self.body.coords(item, x1-pad, y1-pad, x2+pad, y2+pad)

                self.animate(ring, channel="picker")

    def set_emoji(self, emoji):
        self.emoji = emoji
        self.preview_request()
        self.draw()

    def preview_request(self):
        if self.render:
            self.render.cancel()
        self.render = self.pool.submit(FolderIconGenerator.preview, self.color, self.emoji)
        self.after(12, self.preview_ready, self.render)

    def preview_ready(self, future):
        if future != self.render:
            return
        if not future.done():
            self.after(12, self.preview_ready, future)
            return
        try:
            self.preview = future.result()
        except (OSError, ValueError):
            self.notify(self.tr("Preview unavailable", "Vista previa no disponible"), "error")
            return
        if self.page == 0:
            self.draw()
            self.pulse_preview()

    def pulse_preview(self):
        body = self.body
        ids = body.find_withtag("preview")
        if not ids:
            return
        item = ids[0]
        x, y = body.coords(item)
        self.animate(lambda progress: body.coords(item, x, y - body.px(6)*(1-progress)))

    def favorite(self):
        name = simpledialog.askstring(self.tr("Favorite", "Favorito"), self.tr("Color name", "Nombre del color"),
                                      initialvalue=self.app_state.favorites.get(self.color, self.color), parent=self)
        if name and name.strip():
            self.app_state.set_favorite(self.color, name)
            self.notify(self.tr("Favorite saved", "Favorito guardado"), "good")
            self.draw()

    def selection(self, y):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        for i, folder in enumerate(dict.fromkeys([*self.folders, *self.results])):
            b.rect(x, y, w, 72, t["card"], 12, t["line"])
            name = folder.name
            limit = max(10, int((w-105)/9))
            b.label(x+14, y+22, name if len(name) <= limit else name[:limit-1]+"…", 14, bold=True)
            message, tone = self.results.get(folder, ("", "muted"))
            b.label(x+14, y+47, message, 13, t[tone])
            if folder in self.folders:
                b.button(f"remove{i}", x+w-46, y+18, 34, 36, "×", lambda path=folder: self.remove(path),
                         disabled=self.busy, hint=str(folder))
                b.button(f"tools{i}", x+w-86, y+18, 34, 36, "", lambda path=folder: self.folder_tools(path),
                         icon="\ue712", disabled=self.busy, hint=self.tr("Folder options", "Opciones de carpeta"))
            y += 80
        return y

    def folder_tools(self, folder):
        menu_widget = tk.Menu(self, tearoff=False)
        menu_widget.add_command(label=self.tr("Copy path", "Copiar ruta"), command=lambda: self.copy(folder))
        menu_widget.add_command(label=self.tr("Rename…", "Renombrar…"), command=lambda: self.rename(folder))
        menu_widget.tk_popup(self.winfo_pointerx(), self.winfo_pointery())

    def copy(self, path):
        self.clipboard_clear()
        self.clipboard_append(str(path))
        self.notify(self.tr("Path copied", "Ruta copiada"))

    def rename(self, folder):
        name = simpledialog.askstring(self.tr("Rename folder", "Renombrar carpeta"),
                                      self.tr("Links to this path may stop working. New name",
                                              "Los enlaces a esta ruta podrían fallar. Nuevo nombre"),
                                      initialvalue=folder.name, parent=self)
        if not name or name == folder.name:
            return
        try:
            target = F.rename(str(folder), name, self.folders[folder])
            self.folders = {target if item == folder else item: key for item, key in self.folders.items()}
            self.results[target] = self.results.pop(folder, ("", "muted"))
            self.undo.clear()
            self.app_state.renamed(folder, target)
            self.draw()
        except (ValueError, OSError):
            self.notify(self.tr("Invalid name, conflict or access denied.",
                                "Nombre inválido, conflicto o acceso denegado."), "error")

    def remove(self, path):
        self.folders.pop(path)
        self.results.pop(path, None)
        self.draw()

    def browse(self):
        path = filedialog.askdirectory(parent=self, title=self.tr("Select a folder", "Elige una carpeta"),
                                       mustexist=True)
        if path:
            self._set_folder(path)

    def _set_folder(self, path, *, redraw=True):
        try:
            folder = F._validate_folder(path)
            key = identity(folder.lstat())
            style = F.current_style(folder)
            if key not in self.folders.values():
                self.folders[folder] = key
            label = self.tr("Applied", "Aplicado")+"  "+style[0] if style else self.tr("Ready", "Lista")
            self.results[folder] = (label, "muted")
            self.notify(label, "good")
            if redraw:
                self.draw()
            return True
        except (OSError, ValueError):
            self.notify(self.tr("Folder unavailable or protected.", "Carpeta inaccesible o protegida."), "error")
            return False

    def flash_drop(self, tone):
        if self.page != 0:
            return
        shape = self.drop_shape
        tint = self.theme[tone]
        background = self.theme["inset"]
        border = self.theme["line"]

        def fade(amount):
            self.body.itemconfigure(shape, fill=blend(background, tint, .18*(1-amount)),
                                    outline=blend(tint, border, amount))

        self.animate(fade, channel="feedback", duration=.38)

    def drop_hover(self, event):
        if self.page or self.drag or self.busy or not hasattr(self, "drop_shape"):
            return
        x, y, w, h = self.drop_area
        inside = event and x <= event.x/self.scale <= x+w and y <= self.body.canvasy(event.y)/self.scale <= y+h
        self.body.itemconfigure(self.drop_shape, outline=self.theme["accent" if inside else "line"])

    def enter(self, event):
        if self.page != 0 or self.busy or not self.settings.enable_drag_drop:
            return "refuse_drop"
        self.drag = True
        self.draw()
        shape = self.drop_shape
        self.animate(lambda t: self.body.itemconfigure(shape, fill=blend(self.theme["inset"],
                                                                        self.theme["active"], t)),
                     channel="feedback")
        self.pulse_preview()
        return "copy"

    def leave(self, event):
        self.drag = False
        self.draw()
        return "refuse_drop"

    def drop(self, event):
        if not self.drag or self.busy or not self.settings.enable_drag_drop:
            return "refuse_drop"
        self.drag = False
        paths = self.tk.splitlist(event.data)
        accepted = sum(self._set_folder(path, redraw=False) for path in paths)
        if accepted != len(paths):
            self.notify(self.tr(f"{accepted} accepted · {len(paths)-accepted} rejected",
                                f"{accepted} aceptadas · {len(paths)-accepted} rechazadas"), "error")
        self.draw()
        self.flash_drop("good" if accepted == len(paths) and accepted else "error")
        if accepted:
            self.pulse_preview()
        return "copy" if accepted else "refuse_drop"

    def cancel(self):
        self.cancelled = True

    def run(self, action):
        if self.busy or (action == "apply" and not self.valid):
            return
        self.busy, self.cancelled = True, False
        self.results.clear()
        self.pending = list(reversed(self.undo)) if action == "undo" else list(self.folders)
        self.undo = []
        self.operation = action
        self.style = (self.color, self.emoji)
        self.total = len(self.pending)
        self.last_progress = 0
        self.draw()
        self.next_folder()

    def next_folder(self):
        if self.cancelled or not self.pending:
            if self.cancelled and self.operation == "undo":
                self.undo = list(reversed(self.pending))
            self.busy = False
            self.draw()
            failed = sum(tone == "error" for _, tone in self.results.values())
            success = len(self.results)-failed
            if success and not failed:
                self.pulse_preview()
                self.flash_drop("good")
            elif failed:
                self.flash_drop("error")
            self.notify(self.tr(f"{success} completed · {failed} failed · {len(self.pending)} cancelled",
                                f"{success} completadas · {failed} fallidas · {len(self.pending)} canceladas"),
                        "error" if failed else "good")
            return
        item = self.pending.pop(0)
        path = item.folder if self.operation == "undo" else item
        self.notify(f"{self.total-len(self.pending)} / {self.total}   {path.name}")
        if self.operation == "undo":
            future = self.pool.submit(F.undo, item)
        else:
            future = self.pool.submit(self.change, path, self.folders[path])
        self.after(16, self.complete, future, path)

    def change(self, path, expected):
        if self.operation == "restore":
            return F.restore_folder(str(path), expected=expected)
        return F.apply_color(str(path), self.style[0], emoji=self.style[1], expected=expected)

    def complete(self, future, path):
        if not future.done():
            self.after(16, self.complete, future, path)
            return
        try:
            result = future.result()
            if not result.success:
                raise OSError(result.error)
            if result.undo:
                self.undo.append(result.undo)
            style = F.current_style(path)
            color = style[0] if style else self.style[0]
            label = self.tr("Applied", "Aplicado")+"  "+color if style else self.tr("Restored", "Restaurada")
            self.results[path] = (label, "good")
            if result.undo or self.operation == "undo":
                try:
                    self.app_state.record_color_application(path, color, "generated_color" if style else "restored")
                except OSError:
                    self.results[path] = (self.tr("Saved · History error", "Guardado · Error de historial"), "error")
        except (OSError, ValueError):
            self.results[path] = (self.tr("Conflict or access denied", "Conflicto o acceso denegado"), "error")
        self.draw()
        self.next_folder()

    def library(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        y = 78
        favorites = self.page == 1
        entries = self.app_state.favorites if favorites else self.app_state.history
        if not favorites:
            b.button("clear", x+w-96, 19, 96, 38, self.tr("Clear", "Borrar"), self.clear_history)
            for i, color in enumerate(self.app_state.recent_colors):
                b.button(f"recent{i}", x+i*w/10, y, w/10-4, 30, "", lambda c=color: self.use(c),
                         fill=color, hint=color)
            if self.app_state.recent_colors:
                y += 46
        if not entries:
            b.label(x, y+18, self.tr("No favorites yet", "Sin favoritos") if favorites else
                    self.tr("No recent folders", "Sin carpetas recientes"), 16, t["muted"])
        for i, item in enumerate(entries):
            emoji = ""
            b.rect(x, y, w, 78, t["card"], 14, t["line"])
            if favorites:
                color, name = item, entries[item]
                label = color
                use = lambda c=color: self.use(c)
                b.button(f"edit{i}", x+w-84, y+21, 34, 36, "", lambda c=color: self.edit_favorite(c),
                         icon="\ue70f", hint=self.tr("Edit name", "Editar nombre"))
                b.button(f"delete{i}", x+w-44, y+21, 34, 36, "×", lambda c=color: self.delete_favorite(c),
                         hint=self.tr("Delete favorite", "Quitar favorito"))
            else:
                name, path = item.name, Path(item.path)
                try:
                    style = F.current_style(path)
                    color, emoji = style or (None, "")
                    label = color or self.tr("No active color", "Sin color activo")
                except FileNotFoundError:
                    color, label = None, self.tr("Moved or deleted", "Movida o eliminada")
                except (OSError, ValueError):
                    color, label = None, self.tr("Unavailable", "Inaccesible")
                use = lambda p=path, c=color, mark=emoji: self.use(c, p, mark)
                b.button(f"open{i}", x+w-44, y+21, 34, 36, "", lambda p=path: self.open_folder(p),
                         icon="\ue8e5", hint=str(path))
            b.button(f"use{i}", x+10, y+12, 54, 54, "", use, hint=self.tr("Use", "Usar")+"  "+name)
            if color:
                b.picture(x+37, y+39, FolderIconGenerator.preview(color, emoji, size=48), 44, tag=f"use{i}")
            else:
                b.label(x+37, y+39, "\ue8b7", 20, t["muted"], anchor="center", family="Segoe MDL2 Assets")
            limit = max(8, int((w-175)/9))
            b.label(x+78, y+26, name if len(name) <= limit else name[:limit-1]+"…", 15, bold=True)
            b.label(x+78, y+52, label, 13, t["muted"])
            y += 88
        return y

    def use(self, color, path=None, emoji=""):
        self.emoji = emoji
        self.navigate(0)
        if color:
            self.select(color)
        if path:
            self._set_folder(str(path))

    def open_folder(self, path):
        try:
            os.startfile(F._validate_folder(str(path)))
        except (OSError, ValueError):
            self.notify(self.tr("Folder unavailable", "Carpeta inaccesible"), "error")

    def edit_favorite(self, color):
        self.select(color)
        self.favorite()

    def delete_favorite(self, color):
        self.app_state.set_favorite(color, None)
        self.draw()

    def clear_history(self):
        if messagebox.askyesno(self.tr("Clear history", "Borrar historial"),
                               self.tr("Remove local history only?", "¿Borrar solo el historial local?"), parent=self):
            self.app_state.clear_history()
            self.draw()

    def preferences(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        y = 74
        b.button("about", x+w-112, 18, 112, 38, self.tr("About", "Acerca de"), lambda: self.navigate(4))
        for field, title, values, names in (
            ("language", self.tr("Language", "Idioma"), ("en", "es"), ("English", "Español")),
            ("appearance_mode", self.tr("Theme", "Tema"), ("light", "dark", "system"),
             (self.tr("Light", "Claro"), self.tr("Dark", "Oscuro"), self.tr("System", "Sistema"))),
            ("ui_scale", self.tr("Scale", "Escala"), SCALE_OPTIONS, SCALE_OPTIONS),
            ("max_history_items", self.tr("History limit", "Límite de historial"), (10, 20, 30, 50),
             ("10", "20", "30", "50")),
        ):
            b.rect(x, y, w, 92, t["card"], 14, t["line"])
            b.label(x+16, y+23, title, 15, bold=True)
            cell = (w-28)/len(values)
            for i, (value, name) in enumerate(zip(values, names)):
                b.button(field+str(i), x+14+i*cell, y+44, cell-5, 36, name,
                         lambda f=field, v=value: self.preference(f, v), active=getattr(self.settings, field)==value)
            y += 102
        for field, title in (("enable_drag_drop", self.tr("Drag and drop", "Arrastrar y soltar")),
                             ("remember_history", self.tr("Folder history", "Historial de carpetas")),
                             ("reduced_motion", self.tr("Reduce motion", "Reducir movimiento")),
                             ("menu", self.tr("Explorer menu", "Menú de Explorer")),
                             ("startup", self.tr("Start with Windows", "Iniciar con Windows"))):
            if field == "menu":
                checked = menu.enabled()
            elif field == "startup":
                checked = integration.startup_enabled()
            else:
                checked = getattr(self.settings, field)
            b.rect(x, y, w, 56, t["card"], 14, t["line"])
            b.label(x+14, y+28, title, 14, bold=True)
            b.button(field, x+w-88, y+10, 74, 36, self.tr("On", "Sí") if checked else self.tr("Off", "No"),
                     lambda f=field, value=not checked: self.preference(f, value), active=checked)
            y += 66
        b.label(x+10, y+12, self.tr("Explorer · Show more options", "Explorer · Mostrar más opciones"),
                13, t["muted"])
        return y+32

    def about(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        b.button("back", x+w-92, 18, 92, 38, self.tr("Back", "Volver"), lambda: self.navigate(3))
        b.rect(x, 74, w, 126, t["card"], 18, t["line"])
        b.picture(x+49, 137, self.brand, 62, 50)
        b.label(x+94, 112, "Carpet Color", 20, bold=True)
        b.label(x+94, 140, f"v{__version__}  ·  Color Fold", 14, t["accent"])
        b.label(x+94, 166, "Yeremy Acuña Chavez", 13 if w > 280 else 11, t["muted"])
        y = 214
        sections = (
            (self.tr("Permissions", "Permisos"),
             self.tr("Runs with your account. Applying a color needs write access to the selected folder. "
                     "The app writes desktop.ini and a hidden icon. Restore uses the local recovery record.",
                     "Usa tu cuenta. Aplicar un color requiere permiso de escritura en la carpeta elegida. "
                     "La app escribe desktop.ini y un icono oculto. Restaurar usa el registro local.")),
            (self.tr("Privacy", "Privacidad"),
             self.tr("Preferences and recovery records stay in LocalAppData. Clear Recents to remove history. "
                     "The Explorer menu and startup are optional.",
                     "Los ajustes y la recuperación se guardan en LocalAppData. Borra Recientes para limpiar "
                     "el historial. El menú de Explorer y el inicio automático son opcionales.")),
            (self.tr("Credits", "Créditos"),
             self.tr("Design and development by Yeremy Acuña Chavez. Folder artwork from your Windows installation. "
                     "Python, CustomTkinter, Pillow, tkinterdnd2, PyInstaller and Inno Setup.",
                     "Diseño y desarrollo de Yeremy Acuña Chavez. Iconos de tu instalación de Windows. "
                     "Python, CustomTkinter, Pillow, tkinterdnd2, PyInstaller e Inno Setup.")),
        )
        for title, description in sections:
            text = b.label(x+16, y+48, description, 14, t["muted"], anchor="nw", width=w-32)
            height = (b.bbox(text)[3]-b.bbox(text)[1])/self.scale + 68
            card = b.rect(x, y, w, height, t["card"], 14, t["line"])
            b.tag_lower(card, text)
            b.label(x+16, y+25, title, 16, bold=True)
            y += height+12
        b.button("source", x, y, (w-10)/2, 38, "GitHub",
                 lambda: os.startfile("https://github.com/yeremyacuna/carpet-color"))
        b.button("license", x+(w+10)/2, y, (w-10)/2, 38, "GPL-3.0",
                 lambda: os.startfile(str(resource_path("LICENSE"))))
        return y+42

    def preference(self, field, value):
        try:
            if field == "menu":
                menu.configure(value, self.settings.language)
            elif field == "startup":
                integration.set_startup(value)
            else:
                if field == "language" and menu.enabled():
                    menu.configure(True, value)
                setattr(self.settings, field, value)
                if field == "appearance_mode":
                    ctk.set_appearance_mode(value)
                if field == "reduced_motion" and value:
                    for job in self.animations.values():
                        self.after_cancel(job)
                    self.animations.clear()
                    self.rail = 72 if self.settings.collapsed else 200
                if field == "max_history_items":
                    self.app_state.history = self.app_state.history[:value]
                self.save()
            self.draw()
        except (OSError, ValueError):
            self.notify(self.tr("Check the executable and your account permissions.",
                                "Comprueba el ejecutable y los permisos de tu cuenta."), "error")

    def _set_theme(self, value):
        self.preference("appearance_mode", value.lower())
