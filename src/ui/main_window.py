from __future__ import annotations

import ctypes
import time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from tkinter import font

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

from src import __version__
from src.core import appearance, branding
from src.core.app_state import AppState, SCALE_OPTIONS
from src.ui.dashboard.about import About
from src.ui.dashboard.favorites import Favorites
from src.ui.dashboard.home import Home
from src.ui.dashboard.mark_gallery import MarkGallery
from src.ui.dashboard.personalization import Personalization
from src.ui.dashboard.recents import Recents
from src.ui.dashboard.settings import Settings
from src.ui.dashboard.update_panel import UpdatePanel
from src.ui.shared.controls import Surface, blend
from src.ui.shared.window_frame import WindowFrame
from src.ui.shared.theme import (DARK, LIGHT, RAIL_WIDTH, RAIL_COLLAPSED, CONTENT_LIMIT,
                                 MOTION_SECONDS)
from src.ui.batch import BatchController


PAGES = (("Dashboard", "Inicio", "\ue80f"), ("Favorites", "Favoritos", "\ue734"),
         ("Recents", "Recientes", "\ue81c"), ("Personalization", "Personalización", "\ue790"),
         ("Settings", "Ajustes", "\ue713"), ("Help and updates", "Ayuda y actualizaciones", "\ue946"))
NAV_PAGES = (0, 1, 2, 5, 3, 4)


class MainWindow(Home, Favorites, Recents, Settings, About, MarkGallery, Personalization,
                 UpdatePanel, ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self, state_path=None):
        self.app_state = AppState(state_path)
        self.settings = self.app_state.settings
        self.load_appearance()
        ctk.set_appearance_mode(self.settings.appearance_mode)
        super().__init__()
        self.family = "Segoe UI Variable" if "Segoe UI Variable" in font.families(self) else "Segoe UI"
        self.review = self.app_state.state_path.name == "review-state.json"
        self.title("Carpet Color")
        self.window_icons = branding.WindowIcons()
        self.load_brand()
        self.geometry("1150x720")
        self.minsize(360, 420)
        self.nav, self.body, self.footer, self.topbar = (Surface(self) for _ in range(4))
        self.topbar.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.window_frame = WindowFrame(self)
        self.after_idle(self.window_frame.apply)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.body.grid(row=1, column=1, sticky="nsew")
        self.bar = ctk.CTkScrollbar(self, command=self.body.yview, width=12)
        self.body.configure(yscrollcommand=self.scrollbar)
        self.footer.grid(row=2, column=1, sticky="ew")
        self.page = 0
        self.folders = {}
        self.batch = BatchController(self)
        self.emoji = ""
        self.color = self.app_state.recent_colors[0] if self.app_state.recent_colors else "#3B82F6"
        self.valid = True
        self.status = self.tooltip = ""
        self.tone = "muted"
        self.drag = False
        self.preview = None
        self.symbol_id = ""
        self.render = None
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.init_updates()
        self.animations = {}
        self.frame = 0
        self.compact = None
        self.rail = RAIL_COLLAPSED if self.settings.collapsed else RAIL_WIDTH
        self.fields = [tk.Entry(self.body, relief="flat", justify="center", highlightthickness=1)
                       for _ in range(4)]
        for field in self.fields:
            field.bind("<KeyRelease>", self.edit)
            field.bind("<Return>", lambda event: self.select(self.color) if self.valid else None)
            field.bind("<FocusIn>", self.scroll_to_field)
        self.ink_field = tk.Entry(self.body, relief="flat", justify="center", highlightthickness=1)
        self.ink_field.insert(0, self.settings.symbol_color)
        self.ink_field.bind("<Return>", lambda event: self.set_ink(self.ink_field.get()))
        self.ink_field.bind("<FocusIn>", self.scroll_to_field)
        self.search_field = tk.Entry(self.body, relief="flat", highlightthickness=1)
        self.search_field.bind("<KeyRelease>", self.search_recent)
        self.search_field.bind("<FocusIn>", self.scroll_to_field)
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
        for key in ("F11", "F12"):
            self.bind(f"<{key}>", self.toggle_fullscreen)
        self.bind("<Control-b>", lambda event: self.toggle())
        for digit in "123456789":
            self.bind(f"<Control-Key-{digit}>", lambda event, key=digit: self.style_shortcut(key))
        self.bind("<Escape>", lambda event: self.attributes("-fullscreen", False))
        self.bind("<Alt-F4>", lambda event: self.close())
        self.bind("<Control-z>", lambda event: self.run("undo") if self.undo and not self.busy
                  and event.widget not in (*self.fields, self.ink_field, self.search_field) else None)
        self.bind("<Control-o>", lambda event: self.browse() if not self.busy else None)
        for index in range(len(NAV_PAGES)):
            page = NAV_PAGES[index]
            self.bind(f"<Alt-Key-{index+1}>", lambda event, i=page: self.navigate(i))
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
            self.notify(self.tr("Drag and drop unavailable. Click to select a folder.",
                                "Arrastrar no está disponible. Haz clic para elegir una carpeta."), "error")
        self.after_idle(self.draw)
        self.after_idle(self.animate_heading)
        self.after(100, self.monitor)

    def tr(self, en, es):
        return es if self.settings.language == "es" else en

    def close(self):
        if self.busy:
            self.cancel()
            self.notify(self.tr("Finishing current folder…", "Finalizando carpeta…"))
            return
        for job in self.tk.call('after', 'info'):
            self.after_cancel(job)
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.cancel_download.set()
        self.destroy()
        self.window_icons.release()

    def monitor(self):
        if self.theme != self.palette():
            self.draw()
        self.after(400, self.monitor)

    def is_dark(self):
        return ctk.get_appearance_mode() == "Dark"

    def has_theme(self):
        return bool(self.draft or self.saved_theme)

    def appearance_option(self, key):
        return (self.draft or self.saved_theme or {}).get(key, False)

    def palette(self):
        return appearance.resolve(self.draft or self.saved_theme, DARK if self.is_dark() else LIGHT)

    def layout(self, event):
        if event.widget is self:
            self.refresh_icons()
            self.window_frame.apply()
        if event.widget in (self, self.body) and not self.frame:
            self.frame = self.after(16, self.draw)

    def scrollbar(self, start, end):
        self.bar.set(start, end)
        if float(start) == 0 and float(end) == 1:
            self.bar.grid_remove()
        else:
            self.bar.grid(row=1, column=2, sticky="ns")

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
        self.editing_color = None
        if index == 2:
            self.search_field.delete(0, "end")
        self.draft = None
        if index == 5:
            self.draft = self.saved_theme or {"version": 1, "colors": appearance.preset("Fold", self.is_dark()),
                                             "compact": False, "square": False, "sync": False}
        self.drag = False
        self.body.yview_moveto(0)
        self.body.focused = None
        self.status = self.tooltip = ""
        self.draw()
        self.animate_heading()

    def animate_heading(self):
        if not hasattr(self, "heading_item"):
            return
        item = self.heading_item
        start, end = self.theme["accent"], self.theme["text"]
        self.animate(lambda t: self.body.itemconfigure(item, fill=blend(start, end, t)), channel="heading")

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
        text = self.status or self.tr("Ctrl + / −   Zoom     ·     Ctrl + O   Select folder",
                                                     "Ctrl + / −   Zoom     ·     Ctrl + O   Elegir carpeta")
        if self.compact:
            f.label(12, 21, f"v{__version__}", 12, self.theme["muted"])
            text = self.status or self.tr("Full screen · F11", "Pantalla completa · F11")
        f.label(82 if self.compact else 16, 21, text, 13, self.theme[self.tone],
                width=max(100, w-(100 if self.compact else 32)), tag="status")

    def draw(self):
        if self.frame:
            self.after_cancel(self.frame)
        self.frame = 0
        self.scale = self._get_window_scaling() * int(self.settings.ui_scale[:-1]) / 100
        self.theme = self.palette()
        bar_colors = dict(fg_color=self.theme["bg"], button_color=self.theme["accent"],
                          button_hover_color=blend(self.theme["accent"], self.theme["text"], .28))
        if any(self.bar.cget(key) != value for key, value in bar_colors.items()):
            self.bar.configure(**bar_colors)
        width = self.winfo_width() / self.scale
        self.compact = width < 760
        self.topbar.reset(self.scale, self.theme)
        self.topbar.configure(height=self.topbar.px(34))
        self.topbar.button("fullscreen", 6, 1, 36, 32, "", self.toggle_fullscreen, icon="\ue740",
                           fill=self.theme["bg"], hint=self.tr("Full screen · F11 / F12", "Pantalla completa · F11 / F12"),
                           flat=True)
        self.draw_nav(width)
        self.draw_footer()
        b = self.body
        b.reset(self.scale, self.theme)
        self.picker = None
        w = max(250, width - (0 if self.compact else self.rail) - 12)
        self.margin = 12 if self.compact or self.appearance_option("compact") else 24
        self.content = min(CONTENT_LIMIT, w - 2*self.margin)
        self.left = (w-self.content)/2
        self.heading = self.tr(*PAGES[self.nav_index()][:2])
        self.heading_item = b.label(self.left, 38, self.heading, 26, bold=True)
        if self.page == 0:
            bottom = self.dashboard()
        elif self.page == 3:
            bottom = self.preferences()
        elif self.page == 4:
            bottom = self.about()
        elif self.page == 5:
            bottom = self.personalization()
        elif self.page == 1:
            bottom = self.favorites()
        else:
            bottom = self.recents()
        b.configure(scrollregion=(0, 0, b.px(w), b.px(bottom+16)), yscrollincrement=b.px(18))

    def nav_index(self):
        return NAV_PAGES.index(self.page)

    def search_recent(self, event):
        if event.keysym in ("Tab", "Shift_L", "Shift_R", "Left", "Right"):
            return
        self.draw()
        self.search_field.focus_set()

    def draw_nav(self, width):
        n = self.nav
        n.reset(self.scale, self.theme)
        n.grid_forget()
        if self.compact:
            n.configure(height=n.px(62), width=1)
            n.grid(row=3, column=0, columnspan=3, sticky="ew")
        else:
            n.configure(width=n.px(self.rail), height=1)
            n.grid(row=1, column=0, rowspan=2, sticky="ns")
            n.create_rectangle(0, 0, n.px(self.rail), self.winfo_height(), fill=self.theme["card"], width=0)
            n.button("home", 8, 10, self.rail-16, 56, "", lambda: self.navigate(0),
                     fill=self.theme["card"], hint=self.tr("Home", "Inicio"), flat=True)
            icon_width = 40
            text_width = 0
            if self.rail > 164:
                name = n.label(0, 38, "Carpet Color", 17, bold=True, anchor="center", tag="home")
                left, top, right, bottom = n.bbox(name)
                text_width = (right-left)/self.scale
                group = icon_width+10+text_width
                n.coords(name, n.px((self.rail-group)/2+icon_width+10+text_width/2), n.px(38))
            icon_center = (self.rail-text_width-(10 if text_width else 0))/2
            n.picture(icon_center, 38, self.brand, icon_width, icon_width*self.brand.height/self.brand.width, tag="home")
            n.label(18 if self.rail > 164 else self.rail/2, self.winfo_height()/self.scale-58,
                    f"v{__version__}", 12, self.theme["muted"], anchor="w" if self.rail > 164 else "center")
        for index, (en, es, icon) in enumerate(PAGES):
            title = self.tr(en, es)
            page = NAV_PAGES[index]
            if self.compact:
                w = width/len(PAGES)
                if index == 5:
                    title = self.tr("About", "Info")
                if index == 3:
                    title = self.tr("Style", "Estilo")
                n.button(f"nav{index}", w*index+3, 4, w-6, 54, "", lambda i=page: self.navigate(i),
                         active=index == self.nav_index(), hint=title)
                n.label(w*(index+.5), 21, icon, 17, anchor="center", family="Segoe MDL2 Assets",
                        tag=f"nav{index}")
                n.label(w*(index+.5), 43, title, 11, anchor="center", tag=f"nav{index}")
            else:
                n.button(f"nav{index}", 12, 85+index*50, self.rail-24, 42,
                         title if self.rail > 164 else "", lambda i=page: self.navigate(i),
                         active=index == self.nav_index(), icon=icon, hint=title,
                         size=12 if index == 5 else 13 if index == 3 else 14, flat=True)

    def toggle_fullscreen(self, event=None):
        self.attributes("-fullscreen", not self.attributes("-fullscreen"))
        return "break"

    def style_shortcut(self, key):
        name = self.app_state.style_keys.get(key)
        if name:
            self.use_style(name)
        return "break"

    def toggle(self):
        self.settings.collapsed = not self.settings.collapsed
        self.save()
        start, goal = self.rail, RAIL_COLLAPSED if self.settings.collapsed else RAIL_WIDTH
        self.animate(lambda t: self.resize_rail(round(start + (goal-start)*t)), channel="rail")

    def resize_rail(self, value):
        self.rail = value
        self.draw()

    def animate(self, update, *, channel="preview", duration=MOTION_SECONDS):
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

    @property
    def busy(self):
        return self.batch.busy

    @property
    def undo(self):
        return self.batch.undo

    @property
    def results(self):
        return self.batch.results

    def run(self, action, folders=None):
        if not self.busy and (action != "apply" or self.valid):
            self.batch.start(action, self.folders if folders is None else folders,
                             (self.color, self.emoji, self.settings.sharp))

    def cancel(self):
        self.batch.cancelled = True
