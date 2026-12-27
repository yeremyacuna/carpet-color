from __future__ import annotations

import os
from pathlib import Path
from tkinter import TclError, Toplevel, filedialog, font, messagebox

import customtkinter as ctk
from PIL import Image, ImageColor

from src.core.app_state import AppState
from src.core.folder_manager import FolderManager
from src.core.icon_generator import FolderIconGenerator, IconGenerationError, normalize_hex_color, resource_path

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
PRESETS = ("#0B1437", "#3B82F6", "#0EA5E9", "#14B8A6", "#6366F1",
           "#8B5CF6", "#F472B6", "#F59E0B", "#F8FAFC")
SCALES = ("90%", "100%", "110%", "125%")
THEMES = ("Light", "Dark", "System")


class MainWindow(ctk.CTk, TkinterDnD.DnDWrapper if TkinterDnD else object):
    def __init__(self, state_path: Path | None = None):
        self.app_state = AppState(state_path)
        settings = self.app_state.settings
        ctk.set_appearance_mode(settings.appearance_mode)
        ctk.set_widget_scaling(self._scale_value(settings.ui_scale))
        super().__init__(fg_color=BG)
        available_fonts = {family.casefold() for family in font.families(self)}
        self.family = "Segoe UI Variable" if "segoe ui variable" in available_fonts else "Segoe UI"
        self.dnd_available = False
        if TkinterDnD:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self.dnd_available = True
            except (RuntimeError, TclError):
                pass

        self.title("Carpet Color")
        self.iconbitmap(str(resource_path(APP_ICON)))
        self.geometry("1150x604")
        self.minsize(700, 520)
        initial = self.app_state.recent_colors[0] if self.app_state.recent_colors else PRESETS[1]
        self.folder_path_var = ctk.StringVar()
        self.hex_color_var = ctk.StringVar(value=initial)
        self.status_var = ctk.StringVar()
        self._preview_color = None
        self._preview_image = None
        self._resize_job = None
        self._stacked = None
        self._busy = False
        self._tools = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_workspace()
        self._update_drop_target()
        self.hex_color_var.trace_add("write", self._on_color_changed)
        self._on_color_changed()
        self.bind("<Configure>", self._schedule_layout, add="+")
        self.bind("<F11>", lambda _event: self.attributes("-fullscreen", not self.attributes("-fullscreen")))
        self.bind("<Escape>", lambda _event: self.attributes("-fullscreen", False))
        self.after_idle(self._layout_cards)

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

    def _build_sidebar(self):
        sidebar = self._scrollable(self, SIDEBAR, width=220)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_columnconfigure(0, weight=1)
        with Image.open(resource_path(BRAND_SYMBOL)) as image:
            rgba = image.convert("RGBA")
        left, top, right, bottom = rgba.getchannel("A").point(lambda alpha: 255 if alpha >= 128 else 0).getbbox()
        symbol = rgba.crop((left - 4, top - 4, right + 4, bottom + 4))
        height = 76
        self.brand_image = ctk.CTkImage(symbol, size=(round(height * symbol.width / symbol.height), height))
        self._label(sidebar, image=self.brand_image, fg_color="transparent", anchor="w").grid(
            row=0, column=0, sticky="w", padx=14, pady=(22, 10)
        )
        self._label(sidebar, "Carpet Color", 24, True).grid(row=1, column=0, sticky="ew", padx=14)
        self._label(sidebar, "Make every folder yours.", 14, text_color=MUTED).grid(
            row=2, column=0, sticky="ew", padx=14, pady=(0, 15)
        )
        self._divider(sidebar, 3)
        self._label(sidebar, "Theme", 16, True).grid(row=4, column=0, sticky="ew", padx=14, pady=(12, 4))
        theme = self._segment(sidebar, THEMES, self._set_theme)
        theme.set(self.app_state.settings.appearance_mode.title())
        theme.grid(row=5, column=0, sticky="ew", padx=14)
        self._divider(sidebar, 6)
        self._label(sidebar, "Scale", 16, True).grid(row=7, column=0, sticky="ew", padx=14, pady=(12, 4))
        scale = self._segment(sidebar, SCALES, self._set_scale)
        scale.set(self.app_state.settings.ui_scale)
        scale.grid(row=8, column=0, sticky="ew", padx=14)
        self._divider(sidebar, 9)
        self.restore_button = self._button(sidebar, "↶  Restore Folder", self._restore_folder)
        self.restore_button.grid(row=10, column=0, sticky="ew", padx=14, pady=(16, 8))
        self._button(sidebar, "History and settings", self._show_tools, height=34).grid(
            row=11, column=0, sticky="ew", padx=14, pady=(0, 16)
        )

    @staticmethod
    def _divider(parent, row):
        ctk.CTkFrame(parent, height=1, corner_radius=0, fg_color=BORDER).grid(
            row=row, column=0, sticky="ew", padx=14, pady=(15, 0)
        )

    def _segment(self, parent, values, command):
        return ctk.CTkSegmentedButton(
            parent, values=list(values), height=36, font=self._font(13, bold=True),
            fg_color=BORDER, text_color=TEXT, selected_color=("#FFFFFF", "#234783"),
            selected_hover_color=HOVER, unselected_color=INSET, unselected_hover_color=HOVER, command=command,
        )

    def _build_workspace(self):
        workspace = self._scrollable(self, BG)
        workspace.grid(row=0, column=1, sticky="nsew")
        workspace.grid_columnconfigure(0, weight=1)
        header = ctk.CTkFrame(workspace, fg_color=BG)
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(20, 16))
        header.grid_columnconfigure(0, weight=1)
        light = self._header_accent(BG[0], ("#8B5CF6", "#F472B6", "#F59E0B"), 0.23)
        dark = self._header_accent(BG[1], ("#3B82F6", "#8B5CF6", "#F472B6"), 0.46)
        accent = ctk.CTkImage(light, dark, (275, 85))
        self.header_accent = self._label(header, image=accent, anchor="e", fg_color=BG)
        self.heading = self._label(header, "Change folder color", 34, True)
        self.heading.grid(row=0, column=0, sticky="w")
        self.subtitle = self._label(header, "Choose a target folder and apply a custom color.", 16, text_color=MUTED)
        self.subtitle.grid(row=1, column=0, sticky="w", pady=(3, 5))
        self.cards_header = header
        self.cards = ctk.CTkFrame(workspace, fg_color="transparent")
        self.cards.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 22))
        self.target = ctk.CTkFrame(self.cards, corner_radius=18, fg_color=CARD, border_width=1, border_color=BORDER)
        self.color = ctk.CTkFrame(self.cards, corner_radius=18, fg_color=CARD, border_width=1, border_color=BORDER)
        for card in (self.target, self.color):
            card.grid_columnconfigure(0, weight=1)
        self._build_target()
        self._build_color()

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

    def _build_target(self):
        target = self.target
        self._label(target, "Target folder", 23, True).grid(row=0, column=0, sticky="ew", padx=18, pady=(15, 2))
        self._label(target, "Select the folder you want to color.", text_color=MUTED).grid(
            row=1, column=0, sticky="ew", padx=18, pady=(0, 14)
        )
        self.path_entry = ctk.CTkEntry(
            target, width=100, height=40, textvariable=self.folder_path_var, state="readonly",
            font=self._font(14), fg_color=INSET, border_color=BORDER, text_color=TEXT,
        )
        self.path_entry.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 16))
        self.drop_area = ctk.CTkFrame(target, corner_radius=13, fg_color=INSET, border_width=1, border_color=BORDER)
        self.drop_area.grid(row=3, column=0, sticky="nsew", padx=18)
        self.drop_area.grid_columnconfigure(0, weight=1)
        target.grid_rowconfigure(3, weight=1)
        self._label(self.drop_area, "⇧", 46, anchor="center", text_color=("#245DAD", "#73BDFF")).grid(
            row=0, column=0, pady=(24, 0)
        )
        self.drop_label = self._label(self.drop_area, "", 16, True, anchor="center")
        self.drop_label.grid(row=1, column=0, sticky="ew", padx=6, pady=(2, 0))
        self._label(self.drop_area, "or click Browse Folder below", 13, anchor="center", text_color=MUTED).grid(
            row=2, column=0, sticky="ew", padx=6, pady=(0, 21)
        )
        self.browse_button = self._button(target, "Browse Folder", self._browse_folder)
        self.browse_button.grid(row=4, column=0, sticky="ew", padx=18, pady=16)

    def _build_color(self):
        color = self.color
        self._label(color, "Color", 23, True).grid(row=0, column=0, sticky="ew", padx=18, pady=(15, 2))
        self._label(color, "Pick a color or enter a HEX value.", text_color=MUTED).grid(
            row=1, column=0, sticky="ew", padx=18, pady=(0, 14)
        )
        palette = ctk.CTkFrame(color, fg_color="transparent")
        palette.grid(row=2, column=0, sticky="ew", padx=15)
        self.swatches = {}
        for index, value in enumerate(PRESETS):
            palette.grid_columnconfigure(index, weight=1, uniform="swatches")
            swatch = self._button(
                palette, " ", lambda hex_value=value: self.hex_color_var.set(hex_value), width=24,
                height=33, corner_radius=9, fg_color=value, hover_color=value,
                text_color="#0B1437" if index in (2, 3, 6, 7, 8) else "#FFFFFF",
            )
            swatch.grid(row=0, column=index, sticky="ew", padx=3)
            self.swatches[value] = swatch

        entry = ctk.CTkFrame(color, fg_color="transparent")
        entry.grid(row=3, column=0, sticky="ew", padx=18, pady=14)
        entry.grid_columnconfigure(0, weight=1)
        self.hex_entry = ctk.CTkEntry(
            entry, width=100, height=39, textvariable=self.hex_color_var, font=self._font(15),
            border_color=BORDER, fg_color=INSET, text_color=TEXT,
        )
        self.hex_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.hex_entry.bind("<Return>", lambda _event: self._commit_preview())
        self._button(entry, "Preview", self._commit_preview, width=94).grid(row=0, column=1, sticky="ew")

        actions = ctk.CTkFrame(color, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 16))
        actions.grid_columnconfigure(1, weight=1)
        tile = ctk.CTkFrame(actions, width=136, height=136, corner_radius=23, fg_color=INSET,
                            border_width=1, border_color=BORDER)
        tile.grid(row=0, column=0, rowspan=2, padx=(0, 12), sticky="nw")
        tile.grid_propagate(False)
        tile.grid_columnconfigure(0, weight=1)
        tile.grid_rowconfigure(0, weight=1)
        self.preview_label = self._label(tile, "", 13, anchor="center", wraplength=116)
        self.preview_label.grid(row=0, column=0, sticky="nsew")
        self.preview_error = self._label(tile, "Preview unavailable", 13, anchor="center", wraplength=116)
        action_column = ctk.CTkFrame(actions, fg_color="transparent")
        action_column.grid(row=0, column=1, sticky="new", pady=(10, 4))
        action_column.grid_columnconfigure(0, weight=1)
        self.apply_button = self._button(action_column, "✓  Apply Color", self._apply_color, primary=True, width=120)
        self.apply_button.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.status_label = self._label(
            action_column, textvariable=self.status_var, size=14, text_color=MUTED, wraplength=170,
        )
        self.status_label.grid(row=1, column=0, sticky="ew")
        self.status_label.bind("<Configure>", lambda event: self.status_label.configure(
            wraplength=max(110, int(event.width / self._effective_scale()) - 2)
        ))

    def _schedule_layout(self, event):
        if event.widget is self:
            if self._resize_job:
                self.after_cancel(self._resize_job)
            self._resize_job = self.after(85, self._layout_cards)

    def _layout_cards(self):
        self._resize_job = None
        width = self.winfo_width() / self._effective_scale()
        stacked = width < 975
        content_width = max(270, int(width - 292))
        self.heading.configure(wraplength=content_width)
        self.subtitle.configure(wraplength=content_width)
        if width >= 1025:
            self.header_accent.place(relx=1, rely=1, anchor="se")
            self.heading.lift()
            self.subtitle.lift()
        else:
            self.header_accent.place_forget()
        if self._stacked == stacked:
            return
        self._stacked = stacked
        self.cards.grid_columnconfigure(0, weight=1, minsize=0 if stacked else 260)
        self.cards.grid_columnconfigure(1, weight=0 if stacked else 2, minsize=0 if stacked else 350)
        self.target.grid(row=0, column=0, sticky="nsew", padx=(0, 0 if stacked else 12))
        self.color.grid(row=1 if stacked else 0, column=0 if stacked else 1, sticky="nsew",
                        pady=(12 if stacked else 0, 0))

    def _effective_scale(self):
        return self.cards._get_widget_scaling()

    def _update_drop_target(self):
        enabled = self.dnd_available and self.app_state.settings.enable_drag_drop
        self.drop_label.configure(text="Drag and drop a folder here" if enabled else "Choose a target folder")
        if not self.dnd_available:
            return
        for target in (self.drop_area, *self.drop_area.winfo_children()):
            if enabled:
                target.drop_target_register(DND_FILES)
                target.dnd_bind("<<Drop>>", self._handle_drop)
            else:
                target.drop_target_unregister()

    def _handle_drop(self, event):
        paths = self.tk.splitlist(event.data)
        if len(paths) == 1:
            self._set_folder(paths[0])
        else:
            self._status("Drop one folder at a time.", ERROR)
        return "copy"

    def _browse_folder(self):
        folder = filedialog.askdirectory(parent=self, title="Select a folder", mustexist=True)
        if folder:
            self._set_folder(folder)

    def _set_folder(self, folder):
        try:
            resolved = FolderManager._validate_folder(folder)
        except (OSError, ValueError) as error:
            self._status(str(error), ERROR)
            return
        self.folder_path_var.set(str(resolved))
        self.path_entry.xview_moveto(1)
        self._on_color_changed()

    def _commit_preview(self):
        try:
            self.hex_color_var.set(normalize_hex_color(self.hex_color_var.get()))
        except IconGenerationError as error:
            self._status(str(error), ERROR)

    def _on_color_changed(self, *_args):
        valid = False
        try:
            color = normalize_hex_color(self.hex_color_var.get())
            if color != self._preview_color:
                image = FolderIconGenerator.preview(color)
                if self._preview_image is None:
                    self._preview_image = ctk.CTkImage(image, size=(122, 122))
                    self.preview_label.configure(image=self._preview_image)
                else:
                    self._preview_image.configure(light_image=image)
                self._preview_color = color
            self.preview_error.grid_remove()
            self.preview_label.grid()
            for value, swatch in self.swatches.items():
                swatch.configure(text="✓" if value == color else " ")
            valid = True
        except (IconGenerationError, OSError) as error:
            self._preview_color = None
            self.preview_label.grid_remove()
            self.preview_error.grid(row=0, column=0, sticky="nsew")
            for swatch in self.swatches.values():
                swatch.configure(text=" ")
            self._status(str(error), ERROR)
        if valid:
            self._status("Ready to apply." if self.folder_path_var.get() else "Choose a target folder.",
                         SUCCESS if self.folder_path_var.get() else MUTED)
        self._sync_actions()

    def _sync_actions(self):
        selected = self.folder_path_var.get() and not self._busy
        self.restore_button.configure(state="normal" if selected else "disabled")
        self.apply_button.configure(state="normal" if selected and self._preview_color else "disabled")

    def _status(self, message, color=MUTED):
        self.status_var.set(message)
        self.status_label.configure(text_color=color)

    def _apply_color(self):
        self._run_operation(lambda: FolderManager.apply_color(self.folder_path_var.get(), self.hex_color_var.get()),
                            record_history=True)

    def _restore_folder(self):
        self._run_operation(lambda: FolderManager.restore_folder(self.folder_path_var.get()))

    def _run_operation(self, operation, record_history=False):
        self._busy = True
        self._sync_actions()
        self._status("Updating folder…")
        self.update_idletasks()
        try:
            result = operation()
            if result.success and record_history and result.folder_path and self._preview_color:
                try:
                    self.app_state.record_color_application(result.folder_path, self._preview_color)
                except OSError as error:
                    self._status(f"{result.message} Could not save history: {error}", ERROR)
                    return
            self._status(result.message if result.success else result.error or result.message,
                         SUCCESS if result.success else ERROR)
        finally:
            self._busy = False
            self._sync_actions()

    def _set_theme(self, value):
        ctk.set_appearance_mode(value)
        self.app_state.settings.appearance_mode = value.lower()
        self._save_settings()

    def _set_scale(self, value):
        self.app_state.settings.ui_scale = value
        ctk.set_widget_scaling(self._scale_value(value))
        self._layout_cards()
        self._save_settings()

    def _save_settings(self):
        try:
            self.app_state.save()
        except OSError as error:
            self._status(f"Could not save settings: {error}", ERROR)

    def _show_tools(self):
        if self._tools is not None and self._tools.winfo_exists():
            self._tools.lift()
            self._tools.focus_set()
            return
        # The native dialog stays mapped when the main window redraws its themed title bar.
        self._tools = dialog = Toplevel(self)
        dialog.title("Carpet Color · History and settings")
        dialog.geometry("620x460")
        dialog.minsize(520, 365)
        dialog.transient(self)
        dialog.iconbitmap(str(resource_path(APP_ICON)))
        window = ctk.CTkFrame(dialog, corner_radius=0, fg_color=BG)
        window.pack(fill="both", expand=True)
        window.grid_columnconfigure(0, weight=1)
        window.grid_rowconfigure(3, weight=1)
        settings = self.app_state.settings
        choices = ctk.CTkFrame(window, fg_color=CARD)
        choices.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        for index, (field, label) in enumerate((
            ("enable_drag_drop", "Enable drag and drop"), ("remember_history", "Remember folder history"),
        )):
            box = ctk.CTkCheckBox(choices, text=label, font=self._font(14), text_color=TEXT)
            if getattr(settings, field):
                box.select()
            box.configure(command=lambda name=field, widget=box: self._set_preference(name, widget.get()))
            box.grid(row=index, column=0, sticky="w", padx=12, pady=8)

        self._label(choices, "History limit", 14).grid(row=0, column=1, padx=12, sticky="w")
        limit = ctk.CTkOptionMenu(choices, values=["10", "20", "30", "50"], command=self._set_history_limit)
        limit.set(str(settings.max_history_items))
        limit.grid(row=1, column=1, padx=12, pady=8, sticky="w")
        if self.app_state.recent_colors:
            recent = ctk.CTkFrame(window, fg_color="transparent")
            recent.grid(row=1, column=0, sticky="ew", padx=16, pady=(1, 6))
            self._label(recent, "Recent colors", 14, True).pack(side="left", padx=(0, 10))
            for color in self.app_state.recent_colors[:5]:
                self._button(recent, " ", lambda value=color: self._use_recent_color(dialog, value),
                             fg_color=color, hover_color=color, width=25, height=25).pack(side="left", padx=(0, 4))
        self._label(window, "Recent folders", 18, True).grid(row=2, column=0, sticky="ew", padx=16)
        frame = ctk.CTkScrollableFrame(window, fg_color=CARD)
        frame.grid(row=3, column=0, sticky="nsew", padx=16, pady=8)
        frame.grid_columnconfigure(0, weight=1)
        if not self.app_state.history:
            self._label(frame, "No folders in history.", text_color=MUTED).grid(padx=8, pady=8, sticky="w")
        for row, entry in enumerate(self.app_state.history):
            self._label(frame, f"{entry.name}   {entry.color}", wraplength=220).grid(
                row=row, column=0, sticky="ew", padx=8, pady=4
            )
            self._button(frame, "Use", lambda item=entry: self._use_history(dialog, item), width=56).grid(
                row=row, column=1, padx=4, pady=4
            )
            self._button(frame, "Open", lambda item=entry: self._open_history(item.path), width=65).grid(
                row=row, column=2, padx=4, pady=4
            )
        actions = ctk.CTkFrame(window, fg_color="transparent")
        actions.grid(row=4, column=0, padx=16, pady=(0, 16), sticky="ew")
        self._button(actions, "Copy selected path", self._copy_path).pack(side="left")
        self._button(actions, "Clear history", lambda: self._clear_history(dialog)).pack(side="right")

    def _set_history_limit(self, value):
        self.app_state.settings.max_history_items = int(value)
        self.app_state.history = self.app_state.history[:int(value)]
        self._save_settings()

    def _set_preference(self, name, value):
        setattr(self.app_state.settings, name, bool(value))
        self._update_drop_target()
        self._save_settings()

    def _use_history(self, window, entry):
        self.hex_color_var.set(entry.color)
        self._set_folder(entry.path)
        window.destroy()

    def _open_history(self, path):
        try:
            os.startfile(path)
        except OSError as error:
            messagebox.showerror("Could not open folder", str(error), parent=self._tools)

    def _clear_history(self, window):
        if messagebox.askyesno("Clear history", "Clear the saved folder history?", parent=window):
            self.app_state.history.clear()
            self._save_settings()
            window.destroy()
            self._show_tools()

    def _use_recent_color(self, window, color):
        self.hex_color_var.set(color)
        window.destroy()

    def _copy_path(self):
        path = self.folder_path_var.get()
        if not path:
            messagebox.showinfo("Target folder", "Choose a target folder first.", parent=self._tools)
            return
        self.clipboard_clear()
        self.clipboard_append(path)
        self._tools.destroy()
        self._status("Folder path copied.")

    @staticmethod
    def _scale_value(value):
        return int(value.rstrip("%")) / 100 if value in SCALES else 1.0
