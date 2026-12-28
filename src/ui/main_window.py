from __future__ import annotations

import ctypes
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import os
from pathlib import Path
from threading import Event
import tkinter as tk
from tkinter import TclError, filedialog, font, messagebox, simpledialog

import customtkinter as ctk
from PIL import Image, ImageColor

from src.core import explorer_menu
from src.core.app_state import AppState, SCALE_OPTIONS
from src.core.folder_manager import FolderManager
from src.core.icon_generator import FolderIconGenerator, normalize_hex_color, resource_path
from src.core.palette import EMOJI, PRESETS
from src.ui.color_picker import ColorPicker
from src.ui.strings import error_text, translate

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = TkinterDnD = None


APP_ICON = "assets/icons/carpet-color.ico"
BRAND_SYMBOL = "assets/logos/carpet-color-symbol.png"
BG = ("#F1F1FC", "#080F25")
SIDEBAR = ("#E9EAF9", "#080F23")
CARD = ("#FAFAFF", "#111B37")
INSET = ("#F1F1FD", "#101B36")
BORDER = ("#CED2E9", "#344570")
TEXT = ("#0B1437", "#F8FAFC")
MUTED = ("#4C5676", "#CDD6EB")
BLUE = ("#075DDF", "#075DDF")
HOVER = ("#DFE3F8", "#243759")
SUCCESS = ("#08773B", "#78F3AA")
ERROR = ("#A91C3F", "#FDA6BB")
NAV = (("Browse", "▱"), ("Color", "◉"), ("Recents", "◷"), ("Settings", "⚙"))


def windows_reduced_motion():
    setting = ctypes.c_int(1)
    try:
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(setting), 0)
    except AttributeError:
        pass
    return not setting.value


@dataclass(frozen=True)
class Selection:
    path: Path
    identity: str


class MainWindow(ctk.CTk, TkinterDnD.DnDWrapper if TkinterDnD else object):
    def __init__(self, state_path: Path | None = None):
        self.app_state = AppState(state_path)
        settings = self.app_state.settings
        ctk.set_appearance_mode(settings.appearance_mode)
        ctk.set_widget_scaling(int(settings.ui_scale[:-1]) / 100)
        super().__init__(fg_color=BG)
        self.title("Carpet Color")
        self.iconbitmap(str(resource_path(APP_ICON)))
        self.geometry("1180x740")
        self.minsize(410, 460)
        fonts = {family.casefold() for family in font.families(self)}
        self.family = "Segoe UI Variable" if "segoe ui variable" in fonts else "Segoe UI"
        self.dnd_available = False
        if TkinterDnD:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self.dnd_available = True
            except (RuntimeError, TclError):
                pass

        self.selected = {}
        self.page = "Browse"
        self.preview_color = "#3B82F6"
        self.emoji = ""
        self._compact = None
        self._stack_actions = False
        self._preview_job = self._resize_job = self._drop_job = None
        self._job = None
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="CarpetColor")
        self._cancel = Event()
        self._picker = None
        self._last_results = []
        self._message = ""
        self._message_color = MUTED
        self._message_is_error = False
        self._motion_off = windows_reduced_motion()
        self._motion_tick = 0
        self._drag_active = False
        self._building_shell = False
        self.hex_var = ctk.StringVar(value=self.preview_color)
        self.rgb_vars = [ctk.StringVar(value=str(x)) for x in ImageColor.getrgb(self.preview_color)]
        self.status_var = ctk.StringVar()
        self.bind("<Configure>", self._schedule_layout, add="+")
        for key in ("plus", "equal", "KP_Add"):
            self.bind(f"<Control-{key}>", lambda _e: self._zoom(1))
        for key in ("minus", "KP_Subtract"):
            self.bind(f"<Control-{key}>", lambda _e: self._zoom(-1))
        self.bind("<Control-MouseWheel>", lambda event: self._zoom(1 if event.delta > 0 else -1))
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._build_shell()

    @property
    def prefs(self):
        return self.app_state.settings

    def tr(self, key):
        return translate(self.prefs.language, key)

    def _build_shell(self):
        self._building_shell = True
        if self._resize_job is not None:
            self.after_cancel(self._resize_job)
            self._resize_job = None
        for item in self.winfo_children():
            item.destroy()
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.nav_panel = ctk.CTkFrame(self, fg_color=SIDEBAR, corner_radius=0)
        self.bottom_nav = ctk.CTkFrame(self, fg_color=SIDEBAR, corner_radius=0)
        self.workspace = self._scrollable(self, BG, width=380)
        self.workspace.grid(row=0, column=1, sticky="nsew")
        self.workspace.grid_columnconfigure(0, weight=1)
        for row, cell in enumerate(NAV):
            self.bottom_nav.grid_columnconfigure(row, weight=1, uniform="navigation")
        self._navigation()
        self._build_pages()
        self._announce(self._message, self._message_color, is_error=self._message_is_error)
        self._compact = None
        self._building_shell = False
        self._resize_job = self.after_idle(self._layout)

    def _navigation(self):
        collapsed = self.prefs.sidebar_collapsed
        for child in self.nav_panel.winfo_children() + self.bottom_nav.winfo_children():
            child.destroy()
        with Image.open(resource_path(BRAND_SYMBOL)) as approved:
            rgba = approved.convert("RGBA")
            bounds = rgba.getchannel("A").point(lambda alpha: 255 if alpha >= 128 else 0).getbbox()
            mark = rgba.crop(bounds)
        height = 31 if collapsed else 71
        self.brand = ctk.CTkImage(mark, size=(round(height * mark.width / mark.height), height))
        self._label(self.nav_panel, image=self.brand).grid(
            row=0, column=0, sticky="w", padx=14, pady=(20, 9)
        )
        if not collapsed:
            self._label(self.nav_panel, "Carpet Color", 21, True).grid(row=1, column=0, padx=14, sticky="w")
        self._nav_button(self.nav_panel, "›" if collapsed else "‹  " + self.tr("Collapse navigation"),
                         self._toggle_sidebar, self.tr("Expand navigation" if collapsed else "Collapse navigation"),
                         row=2, compact=collapsed)
        for index, (page, glyph) in enumerate(NAV):
            chosen = page == self.page
            self._nav_button(self.nav_panel, glyph if collapsed else f"{glyph}   {self.tr(page)}",
                             lambda page=page: self._navigate(page), self.tr(page), row=index + 3,
                             compact=collapsed, primary=chosen)
            self._nav_button(self.bottom_nav, f"{glyph}\n{self.tr(page)}",
                             lambda page=page: self._navigate(page), self.tr(page),
                             row=0, column=index, bottom=True, primary=chosen)

    def _nav_button(self, parent, label, command, help_text, *, row, column=0,
                    primary=False, compact=False, bottom=False):
        button = self._button(parent, label, command, primary=primary,
                              width=48 if compact else (57 if bottom else 183),
                              height=47 if bottom else 38, anchor="center" if compact or bottom else "w",
                              font=self._font(11 if bottom else 15, bold=True),
                              corner_radius=6 if bottom else 11, border_spacing=2)
        button.grid(row=row, column=column, sticky="ew", padx=3 if bottom else 9, pady=4)
        if compact:
            self._tooltip(button, help_text)

    def _tooltip(self, widget, text):
        pending = [None]
        popup = [None]

        def show():
            pending[0] = None
            if not widget.winfo_exists():
                return
            window = popup[0] = tk.Toplevel(self)
            window.wm_overrideredirect(True)
            window.geometry(f"+{widget.winfo_rootx() + widget.winfo_width() + 4}+{widget.winfo_rooty()}")
            self._label(window, text, fg_color=CARD).pack(ipadx=7, ipady=3)

        def enter(_event):
            if pending[0] is None and popup[0] is None:
                pending[0] = self.after(450, show)

        def leave(_event):
            if pending[0] is not None:
                self.after_cancel(pending[0])
                pending[0] = None
            if popup[0]:
                popup[0].destroy()
                popup[0] = None

        widget.bind("<Enter>", enter, add="+")
        widget.bind("<Leave>", leave, add="+")
        widget.bind("<FocusIn>", enter, add="+")
        widget.bind("<FocusOut>", leave, add="+")
        widget.bind("<Destroy>", leave, add="+")

    def _build_pages(self):
        self.header = ctk.CTkFrame(self.workspace, fg_color=BG)
        self.header.grid(row=0, column=0, padx=14, pady=(12, 7), sticky="ew")
        self.header.grid_columnconfigure(0, weight=1)
        light = self._header_accent(BG[0], ("#8B5CF6", "#F472B6", "#F59E0B"), 0.23)
        dark = self._header_accent(BG[1], ("#3B82F6", "#8B5CF6", "#F472B6"), 0.46)
        self.accent = ctk.CTkImage(light, dark, (275, 78))
        self.header_ribbon = self._label(self.header, image=self.accent)
        self.header_ribbon.grid(row=0, column=1, sticky="e")
        self.heading = self._label(self.header, "", 27, True)
        self.heading.grid(row=0, column=0, sticky="w")
        self.dashboard = ctk.CTkFrame(self.workspace, fg_color="transparent")
        self.dashboard.grid_columnconfigure((0, 1), weight=1, uniform="cards")
        self.target_card = self._card(self.dashboard)
        self.color_card = self._card(self.dashboard)
        self.recents_card = self._card(self.workspace)
        self.settings_card = self._card(self.workspace)
        self._build_target()
        self._build_color()
        self._build_settings()
        self._render_recents()
        self.status = self._label(self.workspace, textvariable=self.status_var, text_color=MUTED, wraplength=320)
        self.status.grid(row=2, column=0, sticky="ew", padx=17, pady=(0, 8))
        self.buttons = ctk.CTkFrame(self.workspace, fg_color="transparent")
        self.buttons.grid_columnconfigure((0, 1, 2), weight=1, uniform="actions")
        self.apply = self._button(self.buttons, self.tr("Apply Color"), lambda: self._start("apply"), primary=True, width=85)
        self.apply.grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        self.restore = self._button(self.buttons, self.tr("Restore Folder"), lambda: self._start("restore"), width=85)
        self.restore.grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        self.undo = self._button(self.buttons, self.tr("Undo"), lambda: self._start("undo"), width=70)
        self.undo.grid(row=0, column=2, sticky="ew", padx=3, pady=3)
        self.cancel = self._button(self.buttons, self.tr("Cancel remaining"), self._cancel.set, width=100)
        self.cancel.grid(row=1, column=0, columnspan=3, sticky="ew", padx=3, pady=4)
        self.cancel.grid_remove()
        self.result_card = self._card(self.workspace)
        self._render_results()
        self._sync_controls()

    @staticmethod
    def _card(parent):
        card = ctk.CTkFrame(parent, corner_radius=17, fg_color=CARD, border_color=BORDER, border_width=1)
        card.grid_columnconfigure(0, weight=1)
        return card

    def _build_target(self):
        card = self.target_card
        self._label(card, self.tr("Target folders"), 19, True).grid(row=0, column=0, padx=12, pady=(10, 4), sticky="ew")
        self.targets = ctk.CTkFrame(card, fg_color="transparent")
        self.targets.grid(row=1, column=0, padx=10, sticky="ew")
        self.targets.grid_columnconfigure(0, weight=1)
        self.drop = ctk.CTkFrame(card, corner_radius=13, height=110, border_width=1, fg_color=INSET, border_color=BORDER)
        self.drop.grid(row=2, column=0, padx=12, pady=10, sticky="ew")
        self.drop.grid_columnconfigure(0, weight=1)
        self._label(self.drop, "⇧", 30, True, anchor="center").grid(row=0, column=0, padx=8, pady=(12, 0))
        self.drop_text = self._label(self.drop, "", 14, True, anchor="center", justify="center", wraplength=230)
        self.drop_text.grid(row=1, column=0, padx=8, pady=(0, 12), sticky="ew")
        self.browse = self._button(card, self.tr("Browse Folder"), self._browse)
        self.browse.grid(row=3, column=0, padx=12, pady=(0, 12), sticky="ew")
        self.rename = self._button(card, self.tr("Rename folder"), self._rename)
        self.rename.grid(row=4, column=0, padx=12, pady=(0, 12), sticky="ew")
        self._update_drop_target()
        self._render_targets()

    def _build_color(self):
        card = self.color_card
        self._label(card, self.tr("Choose a color"), 19, True).grid(row=0, column=0, padx=12, pady=(10, 3), sticky="ew")
        self.preview = self._label(card, "", anchor="center")
        self.preview.grid(row=1, column=0, sticky="ew", padx=12)
        self.color_name = self._label(card, "", 14, True, anchor="center")
        self.color_name.grid(row=2, column=0, sticky="ew", padx=12)
        self.palette = ctk.CTkFrame(card, fg_color="transparent")
        self.palette.grid(row=3, column=0, padx=9, pady=7, sticky="ew")
        self.palette.grid_columnconfigure(tuple(range(6)), weight=1, uniform="palette")
        self.swatches = {}
        for index, (english, spanish, color) in enumerate(PRESETS):
            ink = "#0B1437" if self._contrast(color) else "#FFFFFF"
            swatch = self._button(self.palette, "", lambda c=color: self._select_color(c),
                                  width=24, height=27, border_width=1, fg_color=color,
                                  hover_color=color, text_color=ink)
            swatch.grid(row=index // 6, column=index % 6, padx=3, pady=3, sticky="ew")
            self.swatches[color] = swatch
            self._tooltip(swatch, f"{spanish if self.prefs.language == 'es' else english}  {color}")
        entry = ctk.CTkFrame(card, fg_color="transparent")
        entry.grid(row=4, column=0, padx=12, pady=4, sticky="ew")
        entry.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="code")
        for index, (label, variable) in enumerate(zip(("HEX", "R", "G", "B"), (self.hex_var, *self.rgb_vars))):
            self._label(entry, label, 12, True).grid(row=0, column=index, padx=2, sticky="w")
            field = ctk.CTkEntry(entry, textvariable=variable, width=54, height=30, font=self._font(13))
            field.grid(row=1, column=index, padx=2, sticky="ew")
            field.bind("<KeyRelease>", lambda _event, index=index: self._read_color(index))
        options = ctk.CTkFrame(card, fg_color="transparent")
        options.grid(row=5, column=0, padx=12, pady=7, sticky="ew")
        options.grid_columnconfigure((0, 1), weight=1, uniform="options")
        self.custom_button = self._button(options, self.tr("Custom color"), self._custom_color, width=99)
        self.favorite_button = self._button(options, self.tr("Save favorite"), self._save_favorite, width=99)
        self._label(card, self.tr("Emoji overlay"), 13, True).grid(row=6, column=0, sticky="w", padx=13)
        self.emoji_menu = ctk.CTkOptionMenu(card, values=[self.tr("None"), *EMOJI[1:]], command=self._set_emoji,
                                            fg_color=BLUE[0], text_color="#FFFFFF")
        self.emoji_menu.set(self.emoji or self.tr("None"))
        self.emoji_menu.grid(row=7, column=0, sticky="ew", padx=12, pady=(3, 10))
        self._refresh_preview()

    def _build_settings(self):
        card = self.settings_card
        menus = (
            ("Theme", [self.tr(t) for t in ("Light", "Dark", "System")],
             self.tr(self.prefs.appearance_mode.title()), self._theme),
            ("Scale", SCALE_OPTIONS, self.prefs.ui_scale, self._scale),
            ("Language", ("English", "Español"), "Español" if self.prefs.language == "es" else "English", self._language),
        )
        card.grid_columnconfigure(1, weight=1)
        for row, (label, values, current, update) in enumerate(menus):
            self._label(card, self.tr(label), 15, True).grid(row=row, column=0, sticky="w", padx=15, pady=7)
            option = ctk.CTkOptionMenu(card, values=list(values), width=110, command=update)
            option.set(current)
            option.grid(row=row, column=1, sticky="ew", padx=14, pady=7)
            if label == "Scale":
                self.scale_control = option
            elif label == "Theme":
                self.theme_control = option
        for row, (key, label) in enumerate((
            ("enable_drag_drop", "Enable drag and drop"),
            ("remember_history", "Remember recent folders"),
            ("reduced_motion", "Reduce motion"),
        ), start=3):
            value = ctk.BooleanVar(value=getattr(self.prefs, key))
            control = ctk.CTkCheckBox(card, text=self.tr(label), variable=value,
                                       command=lambda k=key, v=value: self._preference(k, v.get()))
            control.grid(row=row, column=0, columnspan=2, sticky="w", padx=15, pady=8)
        self._label(card, self.tr("Explorer menu"), 16, True).grid(row=6, column=0, columnspan=2,
                                                                     sticky="w", padx=15, pady=(15, 3))
        self.menu_button = self._button(card, "", self._toggle_menu)
        self.menu_button.grid(row=7, column=0, columnspan=2, sticky="ew", padx=15, pady=4)
        self._label(card, self.tr("On Windows 11, use Show more options in Explorer."),
                    13, text_color=MUTED, wraplength=295).grid(row=8, column=0, columnspan=2,
                                                                       sticky="ew", padx=15, pady=(4, 14))
        self._menu_label()

    def _menu_label(self):
        try:
            active = explorer_menu.enabled()
        except OSError:
            active = False
        self.menu_button.configure(text=self.tr("Disable Explorer menu" if active else "Enable Explorer menu"))

    def _toggle_menu(self):
        try:
            active = explorer_menu.enabled()
            explorer_menu.set_enabled(not active, self.prefs.language)
            self._announce("Explorer menu disabled." if active else "Explorer menu enabled.", SUCCESS)
        except (OSError, ValueError) as error:
            self._error(error)
        self._menu_label()

    def _preference(self, key, value):
        setattr(self.prefs, key, value)
        self._save()
        if key == "enable_drag_drop":
            self._update_drop_target()

    def _save(self):
        try:
            self.app_state.save()
        except OSError as error:
            self._error(error)

    def _theme(self, displayed):
        selected = next(t for t in ("Light", "Dark", "System") if self.tr(t) == displayed)
        self.prefs.appearance_mode = selected.lower()
        ctk.set_appearance_mode(selected.lower())
        self.theme_control.set(displayed)
        self._save()

    def _language(self, value):
        self.prefs.language = "es" if value == "Español" else "en"
        self._save()
        try:
            if explorer_menu.enabled():
                explorer_menu.set_enabled(True, self.prefs.language)
        except OSError as error:
            self._error(error)
        self._build_shell()

    def _scale(self, label):
        self.prefs.ui_scale = label
        ctk.set_widget_scaling(int(label[:-1]) / 100)
        self.scale_control.set(label)
        self._layout()
        self._save()

    def _zoom(self, delta):
        current = SCALE_OPTIONS.index(self.prefs.ui_scale)
        position = max(0, min(len(SCALE_OPTIONS) - 1, current + delta))
        if position != current:
            self._scale(SCALE_OPTIONS[position])
        return "break"

    def _toggle_sidebar(self):
        self.prefs.sidebar_collapsed = not self.prefs.sidebar_collapsed
        self._navigation()
        self._save()

    def _navigate(self, page):
        self.page = page
        self._navigation()
        if page == "Recents":
            self._render_recents()
        self._layout()
        self.workspace._parent_canvas.yview_moveto(0)

    def _schedule_layout(self, event):
        if event.widget is self and not self._building_shell:
            if self._resize_job is not None:
                self.after_cancel(self._resize_job)
            self._resize_job = self.after(55, self._layout)

    def _layout(self):
        if self._resize_job is not None:
            self.after_cancel(self._resize_job)
            self._resize_job = None
        if self._building_shell:
            return
        scale = self.workspace._get_widget_scaling()
        logical = self.winfo_width() / scale
        compact = logical < 850
        if compact != self._compact:
            self._compact = compact
            if compact:
                self.nav_panel.grid_remove()
                self.bottom_nav.grid(row=1, column=0, columnspan=2, sticky="ew")
            else:
                self.bottom_nav.grid_remove()
                self.nav_panel.grid(row=0, column=0, sticky="ns")
        dashboard = self.page in ("Browse", "Color")
        self.heading.configure(text=self.tr(("Target folders" if self.page == "Browse" else "Choose a color")
                                             if dashboard and compact else ("Change folder color" if dashboard else self.page)),
                               wraplength=max(200, logical - (260 if not compact else 44)))
        if compact:
            self.header_ribbon.grid_remove()
        else:
            self.header_ribbon.grid()
        for section in (self.dashboard, self.recents_card, self.settings_card):
            section.grid_remove()
        if dashboard:
            self.custom_button.grid(row=0, column=0, columnspan=2 if compact else 1, padx=3, pady=2, sticky="ew")
            self.favorite_button.grid(row=1 if compact else 0, column=0 if compact else 1,
                                      columnspan=2 if compact else 1, padx=3, pady=2, sticky="ew")
            self.dashboard.grid(row=1, column=0, padx=14, pady=3, sticky="ew")
            self.target_card.grid_remove()
            self.color_card.grid_remove()
            if compact:
                chosen = self.target_card if self.page == "Browse" else self.color_card
                chosen.grid(row=0, column=0, columnspan=2, sticky="ew")
            else:
                self.target_card.grid(row=0, column=0, columnspan=1, padx=(0, 5), sticky="nsew")
                self.color_card.grid(row=0, column=1, columnspan=1, padx=(5, 0), sticky="nsew")
        else:
            panel = self.recents_card if self.page == "Recents" else self.settings_card
            panel.grid(row=1, column=0, padx=14, pady=3, sticky="ew")
        width = max(220, logical - (270 if not compact else 56))
        self.status.configure(wraplength=width)
        if dashboard:
            self._stack_actions = logical < 440
            for index, button in enumerate((self.apply, self.restore, self.undo)):
                button.grid_configure(row=index if self._stack_actions else 0, column=0 if self._stack_actions else index,
                                      columnspan=3 if self._stack_actions else 1)
            if self._job is not None:
                self.cancel.grid_configure(row=3 if self._stack_actions else 1)
            self.buttons.grid(row=3, column=0, padx=14, pady=(0, 7), sticky="ew")
            if self._last_results:
                self.result_card.grid(row=4, column=0, padx=14, pady=(0, 12), sticky="ew")
        else:
            self.buttons.grid_remove()
            self.result_card.grid_remove()

    def _render_targets(self):
        for item in self.targets.winfo_children():
            item.destroy()
        if not self.selected:
            self._label(self.targets, self.tr("No folder selected"), 13, text_color=MUTED).grid(
                row=0, column=0, padx=4, pady=6, sticky="ew"
            )
        for row, (key, target) in enumerate(self.selected.items()):
            label = self._label(self.targets, target.path.name, 14, True, wraplength=205)
            label.grid(row=row, column=0, padx=5, pady=4, sticky="ew")
            self._tooltip(label, str(target.path))
            self._button(self.targets, "×", lambda key=key: self._remove_target(key),
                         width=30, height=28).grid(row=row, column=1, padx=4, pady=3)
        if len(self.selected) > 1:
            self._label(self.targets, self.tr("Use the same color for the listed folders."),
                        12, text_color=MUTED, wraplength=245).grid(row=len(self.selected), column=0, sticky="ew")

    def _remove_target(self, key):
        if self._job:
            return
        self.selected.pop(key, None)
        self._render_targets()
        self._sync_controls()

    def _update_drop_target(self):
        enabled = self.dnd_available and self.prefs.enable_drag_drop
        self.drop_text.configure(text=self.tr("Drag and drop folders here" if enabled else "Choose folders with Browse"))
        if not self.dnd_available:
            return
        for widget in (self.drop, *self.drop.winfo_children()):
            if enabled:
                widget.drop_target_register(DND_FILES)
                for event, callback in (("<<DropEnter>>", self._drag_enter), ("<<DropPosition>>", self._drag_enter),
                                        ("<<DropLeave>>", self._drag_leave), ("<<Drop>>", self._drop_folders)):
                    widget.dnd_bind(event, callback)
            else:
                widget.drop_target_unregister()

    def _drag_enter(self, _event):
        if self._job or not self.prefs.enable_drag_drop:
            return "refuse_drop"
        if not self._drag_active:
            self._drag_active = True
            self.drop_text.configure(text=self.tr("Drop to add folders"))
            self._pulse()
        return "copy"

    def _pulse(self):
        self._drop_job = None
        if not self.drop.winfo_exists() or not self._drag_active:
            return
        self._motion_tick = (self._motion_tick + 1) % 12
        phase = 1 - abs(self._motion_tick - 6) / 6
        # Animate the outline of the active drop target without moving its hit area.
        color = "#%02X%02X%02X" % (round(31 + phase * 38), round(109 + phase * 60), round(215 + phase * 29))
        self.drop.configure(border_color=color, border_width=2)
        if not (self._motion_off or self.prefs.reduced_motion):
            self._drop_job = self.after(45, self._pulse)

    def _drag_leave(self, _event=None):
        self._drag_active = False
        if self._drop_job is not None:
            self.after_cancel(self._drop_job)
            self._drop_job = None
        self.drop.configure(border_width=1, border_color=BORDER)
        self.drop_text.configure(text=self.tr("Drag and drop folders here"))
        return "copy"

    def _drop_folders(self, event):
        self._drag_leave()
        if self._job or not self.prefs.enable_drag_drop:
            return "refuse_drop"
        try:
            paths = self.tk.splitlist(event.data)
        except TclError:
            return "refuse_drop"
        added = self.select_folders(paths)
        if not added:
            self.drop.configure(border_color=ERROR, border_width=2)
            self._drop_job = self.after(650, self._drag_leave)
        return "copy" if added else "refuse_drop"

    def _browse(self):
        folder = filedialog.askdirectory(parent=self, title=self.tr("Select a folder"), mustexist=True)
        if folder:
            self.select_folders([folder])

    def select_folders(self, paths):
        if self._job:
            return False
        accepted = 0
        rejected = []
        for path in paths:
            try:
                target = FolderManager._validate_folder(str(path))
                key = self.app_state.folder_id(target)
                if not key:
                    raise OSError("Folder changed or is unavailable.")
                if key not in self.selected and len(self.selected) >= 50:
                    raise ValueError("Select at most 50 folders.")
                self.selected[key] = Selection(target, key)
                accepted += 1
            except (OSError, ValueError) as error:
                rejected.append((Path(path).name, str(error), True))
        if rejected:
            self._last_results = rejected
            self._render_results()
            self._announce("Select one or more folders.", ERROR)
        elif self.selected:
            self._announce("")
        self._render_targets()
        self._sync_controls()
        return accepted > 0

    @staticmethod
    def _contrast(color):
        return sum(a * b for a, b in zip(ImageColor.getrgb(color), (0.213, 0.715, 0.072))) > 145

    def _read_color(self, source):
        try:
            if source == 0:
                color = normalize_hex_color(self.hex_var.get())
            else:
                rgb = tuple(int(var.get()) for var in self.rgb_vars)
                if any(not 0 <= value <= 255 for value in rgb):
                    raise ValueError
                color = "#{:02X}{:02X}{:02X}".format(*rgb)
        except ValueError:
            self.preview_color = None
            self._announce("Enter a six-digit HEX color or RGB values from 0 to 255.", ERROR)
            self._refresh_preview()
            return
        self._select_color(color, source=source)

    def _select_color(self, color, *, source=None):
        self.preview_color = normalize_hex_color(color)
        if source != 0:
            self.hex_var.set(self.preview_color)
        if source in (None, 0):
            for field, value in zip(self.rgb_vars, ImageColor.getrgb(self.preview_color)):
                field.set(str(value))
        self._announce("")
        self._refresh_preview()

    def _set_emoji(self, selected):
        self.emoji = selected if selected in EMOJI else ""
        self._refresh_preview()

    def _refresh_preview(self):
        if self._preview_job is not None:
            self.after_cancel(self._preview_job)
        self._preview_job = self.after(35, self._draw_preview)
        if hasattr(self, "apply") and self.apply.winfo_exists():
            self._sync_controls()

    def _draw_preview(self):
        self._preview_job = None
        color = self.preview_color
        for value, button in self.swatches.items():
            button.configure(text="✓" if color == value else "", border_width=2 if color == value else 1)
        if color is None:
            self.preview.configure(image=None, text=self.tr("Picture unavailable"))
            self.color_name.configure(text="")
            return
        label = next((names[1] if self.prefs.language == "es" else names[0]
                      for names in PRESETS if names[2] == color), self.tr("Custom color"))
        self.color_name.configure(text=f"{label} · {color}")
        try:
            self.folder_image = ctk.CTkImage(FolderIconGenerator.preview(color, self.emoji), size=(124, 124))
            self.preview.configure(image=self.folder_image, text="")
        except (OSError, ValueError) as error:
            self.preview.configure(image=None, text=self.tr("Picture unavailable"))
            self._error(error)

    def _custom_color(self):
        if self._picker is None or not self._picker.winfo_exists():
            self._picker = ColorPicker(self, self.preview_color or "#3B82F6", self.prefs.language, self._select_color)
        else:
            self._picker.focus_set()

    def _render_recents(self):
        for widget in self.recents_card.winfo_children():
            widget.destroy()
        card = self.recents_card
        self._label(card, self.tr("Favorites"), 18, True).grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 2))
        row = 1
        if not self.app_state.favorites:
            self._label(card, self.tr("No favorites"), 13, text_color=MUTED).grid(row=row, column=0, padx=14, sticky="ew")
            row += 1
        for color, name in self.app_state.favorites.items():
            line = ctk.CTkFrame(card, fg_color=INSET, corner_radius=9)
            line.grid(row=row, column=0, padx=12, pady=3, sticky="ew")
            line.grid_columnconfigure(1, weight=1)
            icon = ctk.CTkImage(FolderIconGenerator.preview(color), size=(34, 34))
            self._label(line, image=icon).grid(row=0, column=0, padx=5)
            self._label(line, f"{name}\n{color}", 13, True, wraplength=135).grid(row=0, column=1, sticky="ew", padx=3)
            self._button(line, self.tr("Use"), lambda c=color: self._use_favorite(c),
                         width=45, height=29).grid(row=0, column=2, padx=2)
            self._button(line, "✎", lambda c=color: self._save_favorite(c),
                         width=30, height=29).grid(row=0, column=3, padx=2)
            self._button(line, "×", lambda c=color: self._remove_favorite(c),
                         width=29, height=29).grid(row=0, column=4, padx=(2, 5))
            row += 1
        self._label(card, self.tr("Recents"), 18, True).grid(row=row, column=0, sticky="ew", padx=14, pady=(11, 2))
        row += 1
        if not self.app_state.history:
            self._label(card, self.tr("No recent folders"), 13, text_color=MUTED).grid(row=row, column=0, padx=14, sticky="ew")
            row += 1
        for entry in self.app_state.history[:self.prefs.max_history_items]:
            status, color = FolderManager.folder_status(entry.path)
            if entry.folder_id and self.app_state.folder_id(Path(entry.path)) not in ("", entry.folder_id):
                status, color = "Changed outside the app", None
            line = ctk.CTkFrame(card, fg_color=INSET, corner_radius=9)
            line.grid(row=row, column=0, padx=12, pady=3, sticky="ew")
            line.grid_columnconfigure(1, weight=1)
            if color:
                mark = ctk.CTkImage(FolderIconGenerator.preview(color), size=(34, 34))
                self._label(line, image=mark).grid(row=0, column=0, rowspan=2, padx=5)
            else:
                self._label(line, "▱", 23).grid(row=0, column=0, rowspan=2, padx=8)
            self._label(line, entry.name, 14, True, wraplength=185).grid(row=0, column=1, sticky="w", padx=4)
            self._label(line, self.tr(status) + (f" · {color}" if color else ""), 12, text_color=MUTED,
                        wraplength=195).grid(row=1, column=1, sticky="w", padx=4)
            if status in ("Applied", "Original", "Legacy customization"):
                self._button(line, self.tr("Use"), lambda path=entry.path: self._use_recent(path),
                             width=49, height=30).grid(row=0, column=2, rowspan=2, padx=4)
            row += 1
        self._button(card, self.tr("Clear history"), self._clear_history).grid(
            row=row, column=0, sticky="w", padx=13, pady=10
        )

    def _save_favorite(self, color=None):
        color = color or self.preview_color
        if color is None:
            self._announce("Enter a six-digit HEX color or RGB values from 0 to 255.", ERROR)
            return
        prompt = self.tr("Favorite name")
        name = simpledialog.askstring(prompt, prompt, initialvalue=self.app_state.favorites.get(color, ""), parent=self)
        if name is not None:
            try:
                self.app_state.remember_favorite(color, name)
                self._render_recents()
            except (OSError, ValueError) as error:
                self._error(error)

    def _use_favorite(self, color):
        self._select_color(color)
        self._navigate("Color")

    def _remove_favorite(self, color):
        self.app_state.favorites.pop(color, None)
        self._save()
        self._render_recents()

    def _use_recent(self, path):
        if self.select_folders([path]):
            self._navigate("Browse")

    def _clear_history(self):
        if messagebox.askyesno(self.tr("Clear history"), self.tr("Clear only the app’s recent records?"), parent=self):
            self.app_state.history.clear()
            self.app_state.recent_colors.clear()
            self._save()
            self._render_recents()

    def _announce(self, text, color=MUTED, *, is_error=False):
        self._message = text
        self._message_color = color
        self._message_is_error = is_error
        message = error_text(self.prefs.language, text) if is_error else self.tr(text)
        self.status_var.set(message)
        if hasattr(self, "status") and self.status.winfo_exists():
            self.status.configure(text_color=color)

    def _error(self, error):
        self._announce(str(error), ERROR, is_error=True)

    def _sync_controls(self):
        busy = self._job is not None
        active = bool(self.selected)
        for widget, enabled in (
            (self.apply, active and self.preview_color is not None),
            (self.restore, active),
            (self.undo, bool(self.app_state.last_batch)),
            (self.rename, len(self.selected) == 1),
            (self.browse, True),
        ):
            widget.configure(state="normal" if enabled and not busy else "disabled")
        if busy:
            self.cancel.grid(row=3 if self._stack_actions else 1)
            self.cancel.configure(state="normal")
        else:
            self.cancel.grid_remove()

    def _rename(self):
        if len(self.selected) != 1:
            self._announce("Select one folder to rename.", ERROR)
            return
        target = next(iter(self.selected.values()))
        name = simpledialog.askstring(self.tr("Rename folder"), self.tr("Folder name"),
                                      initialvalue=target.path.name, parent=self)
        if name is None or name == target.path.name:
            return
        if messagebox.askyesno(self.tr("Rename folder"),
                self.tr("Rename may affect shortcuts or other references to this folder. Continue?"), parent=self):
            self._start("rename", name)

    def _start(self, action, name=""):
        if self._job:
            return
        if action == "undo":
            stored = AppState(self.app_state.state_path).last_batch
            records = stored or self.app_state.last_batch
            if not records:
                self._announce("No changes to undo.", ERROR)
                return
            targets = [Selection(Path(item["path"]), item["id"]) for item in records]
        else:
            if not self.selected or (action == "apply" and self.preview_color is None):
                self._announce("Add a folder before applying a color.", ERROR)
                return
            targets = list(self.selected.values())
            records = []
        self._cancel.clear()
        self._job = self._executor.submit(self._perform, action, targets, records, self.preview_color, self.emoji, name)
        self._announce("Changing folders…")
        self._sync_controls()
        self.after(45, self._finish, action)

    def _perform(self, action, targets, records, color, emoji, name):
        results = []
        for index, target in enumerate(targets):
            record = records[index] if records else None
            if self._cancel.is_set():
                results.append((target, None, "Cancelled", record))
                continue
            if not target.identity or self.app_state.folder_id(target.path) != target.identity:
                results.append((target, None, "Folder changed or is unavailable.", record))
                continue
            if action == "apply":
                result = FolderManager.apply_color(str(target.path), color, emoji=emoji)
            elif action == "restore":
                result = FolderManager.restore_folder(str(target.path))
            elif action == "rename":
                result = FolderManager.rename_folder(str(target.path), name)
            elif record.get("action") == "rename":
                result = FolderManager.rename_folder(str(target.path), record["old_name"])
            else:
                result = FolderManager.undo_folder(str(target.path), expected_revision=record.get("revision"))
            results.append((target, result, result.message, record))
        return results

    def _finish(self, action):
        if not self._job.done():
            self.after(45, self._finish, action)
            return
        future, self._job = self._job, None
        failures = False
        next_batch = []
        result_lines = []
        try:
            for target, result, message, record in future.result():
                if result is None or not result.success:
                    failures = True
                    detail = message if result is None else result.error or message
                    result_lines.append((target.path.name, detail, result is not None))
                    if record:
                        next_batch.append(record)
                    continue
                current = result.folder_path or target.path
                result_lines.append((current.name, result.message, False))
                if action in ("apply", "restore", "rename") and result.changed:
                    item = {"path": str(current), "id": target.identity, "action": action}
                    if action == "rename":
                        item["old_name"] = target.path.name
                    elif result.revision:
                        item["revision"] = result.revision
                    if action == "rename" or result.revision:
                        next_batch.append(item)
                if current != target.path:
                    self.selected[target.identity] = Selection(current, target.identity)
                    for entry in self.app_state.history:
                        if entry.folder_id == target.identity or Path(entry.path) == target.path:
                            entry.name, entry.path, entry.folder_id = current.name, str(current), target.identity
                status, color = FolderManager.folder_status(str(current))
                if status == "Applied" and color:
                    self.app_state.record_color_application(current, color, save=False)
            if action == "undo" or next_batch:
                self.app_state.last_batch = next_batch
            self._save()
        except (OSError, ValueError, RuntimeError) as error:
            failures = True
            result_lines.append(("", str(error), True))
        self._last_results = result_lines
        self._render_results()
        self._render_targets()
        self._announce("Results" if failures else "All folder operations completed.", ERROR if failures else SUCCESS)
        self._sync_controls()
        self._layout()

    def _render_results(self):
        card = self.result_card
        for child in card.winfo_children():
            child.destroy()
        if not self._last_results:
            card.grid_remove()
            return
        self._label(card, self.tr("Results"), 15, True).grid(row=0, column=0, sticky="ew", padx=12, pady=(6, 3))
        for row, (name, status, is_error) in enumerate(self._last_results, start=1):
            message = error_text(self.prefs.language, status) if is_error else self.tr(status)
            self._label(card, f"{name}\n{message}" if name else message, 13, text_color=MUTED, wraplength=295).grid(
                row=row, column=0, padx=12, pady=4, sticky="ew"
            )

    def _close(self):
        if self._job:
            self._cancel.set()
            self.cancel.configure(state="disabled")
            return
        self._executor.shutdown(wait=False)
        self.destroy()


    def _font(self, size=15, *, bold=False):
        return ctk.CTkFont(family=self.family, size=size, weight="bold" if bold else "normal")


    def _label(self, parent, text="", size=15, bold=False, **kwargs):
        options = {"font": self._font(size, bold=bold), "text_color": TEXT, "anchor": "w", "justify": "left"}
        options.update(kwargs)
        return ctk.CTkLabel(parent, text=text, **options)


    def _button(self, parent, text, command, *, primary=False, **kwargs):
        options = {
            "height": 39, "corner_radius": 11, "font": self._font(15, bold=True),
            "fg_color": BLUE if primary else INSET,
            "text_color": "#FFFFFF" if primary else TEXT,
            "hover_color": ("#104FB5", "#2272EE") if primary else HOVER,
            "border_width": 1, "border_color": BLUE if primary else BORDER,
        }
        options.update(kwargs)
        button = ctk.CTkButton(parent, text=text, command=command, **options)
        # CTk paints the button on a canvas, which needs an explicit keyboard focus target.
        canvas = button._canvas
        canvas.configure(takefocus=1)
        normal_border = options["border_color"]
        canvas.bind("<FocusIn>", lambda _event: button.configure(border_color="#3B82F6", border_width=2), "+")
        canvas.bind("<FocusOut>", lambda _event: button.configure(border_color=normal_border, border_width=1), "+")
        canvas.bind("<Return>", lambda _event: button.invoke(), "+")
        canvas.bind("<space>", lambda _event: button.invoke(), "+")
        return button


    @staticmethod
    def _scrollable(parent, color, **kwargs):
        frame = ctk.CTkScrollableFrame(parent, corner_radius=0, fg_color=color,
                                      scrollbar_button_color=BORDER, scrollbar_button_hover_color=HOVER, **kwargs)

        def update_scrollbar(start, end):
            frame._scrollbar.set(start, end)
            if float(start) <= 0 and float(end) >= 1:
                frame._scrollbar.grid_remove()
            else:
                frame._scrollbar.grid()

        frame._parent_canvas.configure(yscrollcommand=update_scrollbar)
        return frame


    @staticmethod
    def _header_accent(background, stops, opacity):
        base = ImageColor.getrgb(background)
        colors = [ImageColor.getrgb(color) for color in stops]
        image = Image.new("RGB", (550, 170), base)
        pixels = []
        for y in range(image.height):
            for x in range(image.width):
                t = x / (image.width - 1)
                wave = (y - 161 + 102 * t ** 2.2) / 38
                band = min(2, max(0, int(wave * 3)))
                fade = max(0, min(1, wave, (image.height - 1 - y) / 26)) * t * opacity
                pixels.append(tuple(round(a + (b - a) * fade) for a, b in zip(base, colors[band])))
        image.putdata(pixels)
        return image
