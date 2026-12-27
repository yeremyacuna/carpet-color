from __future__ import annotations

import os
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

from src.core.app_state import AppState, DEFAULT_MAX_HISTORY
from src.core.folder_manager import FolderManager
from src.core.icon_generator import FolderIconGenerator, IconGenerationError, normalize_hex_color, resource_path

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = None
    TkinterDnD = None


class MainWindow(ctk.CTk, TkinterDnD.DnDWrapper if TkinterDnD else object):
    """Dashboard-style UI for Carpet Color."""

    PRESET_COLORS = (
        "#F97316",
        "#FACC15",
        "#84CC16",
        "#22C55E",
        "#14B8A6",
        "#06B6D4",
        "#3B82F6",
        "#6366F1",
        "#A855F7",
        "#EC4899",
        "#EF4444",
        "#64748B",
    )

    NAV_ITEMS = ("Inicio", "Historial", "Colores", "Iconos", "Configuracion", "Acerca de")

    def __init__(self):
        super().__init__()
        if TkinterDnD:
            self.TkdndVersion = TkinterDnD._require(self)

        self.app_state = AppState()
        ctk.set_appearance_mode(self.app_state.settings.appearance_mode)
        ctk.set_default_color_theme("blue")
        ctk.set_widget_scaling(self._scale_value(self.app_state.settings.ui_scale))

        self.title("Carpet Color")
        self._set_window_icon()
        self.geometry("1180x760")
        self.minsize(900, 600)
        self.resizable(True, True)

        self.folder_path_var = ctk.StringVar()
        self.hex_color_var = ctk.StringVar(value=self.app_state.recent_colors[0] if self.app_state.recent_colors else "#3B82F6")
        self.status_var = ctk.StringVar(value="Selecciona una carpeta y elige un color.")
        self.folder_name_var = ctk.StringVar(value="Sin carpeta seleccionada")
        self.folder_status_var = ctk.StringVar(value="Pendiente")
        self.selected_color_label_var = ctk.StringVar(value=self.hex_color_var.get())
        self.custom_icon_path_var = ctk.StringVar()
        self.current_section = "Inicio"
        self.preview_image = None
        self.preview_size = 220
        self.resize_after_id = None
        self.nav_buttons: dict[str, ctk.CTkButton] = {}

        self._build_shell()
        self._show_section("Inicio")
        self._refresh_color_ui()
        self.bind("<Configure>", self._schedule_resize_refresh)

    def _build_shell(self) -> None:
        self.grid_columnconfigure(0, minsize=232, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, corner_radius=0, fg_color=("#F4F6F8", "#171717"))
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(9, weight=1)

        self._build_branding()
        self._build_navigation()

        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color=("#FFFFFF", "#202020"))
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=0)
        self.content.grid_rowconfigure(1, weight=1)

    def _set_window_icon(self) -> None:
        icon_path = resource_path("assets/logo.ico")
        if icon_path.exists():
            try:
                self.iconbitmap(str(icon_path))
            except Exception:
                pass

    def _build_branding(self) -> None:
        logo_path = resource_path("assets/my_icon.png")
        if logo_path.exists():
            with Image.open(logo_path).convert("RGBA") as logo:
                self.logo_image = ctk.CTkImage(logo, size=(44, 44))
        else:
            self.logo_image = None

        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=20, pady=(24, 20))
        brand.grid_columnconfigure(1, weight=1)

        if self.logo_image:
            ctk.CTkLabel(brand, image=self.logo_image, text="").grid(row=0, column=0, rowspan=2, padx=(0, 12))

        ctk.CTkLabel(brand, text="Carpet Color", font=ctk.CTkFont(size=21, weight="bold"), anchor="w").grid(
            row=0, column=1, sticky="ew"
        )
        ctk.CTkLabel(
            brand,
            text="Personalizacion de carpetas",
            text_color=("#64748B", "#A7AFBD"),
            anchor="w",
        ).grid(row=1, column=1, sticky="ew")

    def _build_navigation(self) -> None:
        for index, item in enumerate(self.NAV_ITEMS, start=1):
            button = ctk.CTkButton(
                self.sidebar,
                text=item,
                height=38,
                anchor="w",
                fg_color="transparent",
                text_color=("#111827", "#F9FAFB"),
                hover_color=("#E5E7EB", "#2F2F2F"),
                command=lambda section=item: self._show_section(section),
            )
            button.grid(row=index, column=0, sticky="ew", padx=14, pady=3)
            self.nav_buttons[item] = button

    def _clear_content(self) -> None:
        if self.resize_after_id:
            self.after_cancel(self.resize_after_id)
            self.resize_after_id = None
        for widget in self.content.winfo_children():
            widget.destroy()

    def _show_section(self, section: str) -> None:
        self.current_section = section
        self._clear_content()
        self._update_nav_state()

        builders = {
            "Inicio": self._build_home,
            "Historial": self._build_history,
            "Colores": self._build_colors,
            "Iconos": self._build_icons,
            "Configuracion": self._build_settings,
            "Acerca de": self._build_about,
        }
        builders[section]()
        self.after_idle(self._refresh_responsive_layout)

    def _update_nav_state(self) -> None:
        for name, button in self.nav_buttons.items():
            active = name == self.current_section
            button.configure(
                fg_color=("#DCEBFF", "#0F3A5F") if active else "transparent",
                text_color=("#0F172A", "#F8FAFC") if active else ("#111827", "#F9FAFB"),
            )

    def _build_header(self, title: str, subtitle: str) -> None:
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=32, pady=(26, 10))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text=title, font=ctk.CTkFont(size=28, weight="bold"), anchor="w").grid(
            row=0, column=0, sticky="ew"
        )
        ctk.CTkLabel(header, text=subtitle, text_color=("#64748B", "#A7AFBD"), anchor="w").grid(
            row=1, column=0, sticky="ew", pady=(6, 0)
        )

    def _build_home(self) -> None:
        self._build_header(
            "Personaliza una carpeta",
            "Selecciona, previsualiza y aplica. Elegir un color nunca modifica la carpeta hasta que pulses Aplicar.",
        )

        body = ctk.CTkFrame(self.content, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=32, pady=(12, 30))
        body.grid_columnconfigure(0, weight=3, uniform="home")
        body.grid_columnconfigure(1, weight=2, uniform="home")
        body.grid_rowconfigure(0, weight=1)

        workspace = ctk.CTkFrame(body, corner_radius=8)
        workspace.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        workspace.grid_columnconfigure(0, weight=1)
        workspace.grid_rowconfigure(1, weight=1)

        self._build_folder_panel(workspace)
        self._build_action_panel(workspace)

        color_panel = ctk.CTkFrame(body, corner_radius=8)
        color_panel.grid(row=0, column=1, sticky="nsew")
        color_panel.grid_columnconfigure(0, weight=1)
        color_panel.grid_rowconfigure(5, weight=1)
        self._build_color_panel(color_panel)

    def _build_folder_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(parent, fg_color="transparent")
        panel.grid(row=0, column=0, sticky="ew", padx=22, pady=(22, 14))
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(panel, text="Carpeta seleccionada", font=ctk.CTkFont(size=18, weight="bold"), anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="ew"
        )

        self.drop_area = ctk.CTkFrame(
            panel,
            corner_radius=8,
            border_width=2,
            border_color=("#CBD5E1", "#3F3F46"),
            fg_color=("#F8FAFC", "#262626"),
        )
        self.drop_area.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(14, 12))
        self.drop_area.grid_columnconfigure(0, weight=1)

        self.folder_name_label = ctk.CTkLabel(
            self.drop_area,
            textvariable=self.folder_name_var,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        )
        self.folder_name_label.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 2))

        self.folder_path_label = ctk.CTkLabel(
            self.drop_area,
            textvariable=self.folder_path_var,
            text_color=("#64748B", "#A7AFBD"),
            anchor="w",
        )
        self.folder_path_label.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 16))

        self._register_drop_target()

        ctk.CTkButton(panel, text="Explorar", width=110, command=self._browse_folder).grid(
            row=2, column=0, sticky="w"
        )
        ctk.CTkButton(panel, text="Copiar ruta", width=110, fg_color="transparent", border_width=1, command=self._copy_path).grid(
            row=2, column=1, sticky="e"
        )

    def _build_action_panel(self, parent: ctk.CTkFrame) -> None:
        actions = ctk.CTkFrame(parent, fg_color="transparent")
        actions.grid(row=1, column=0, sticky="nsew", padx=22, pady=(0, 22))
        actions.grid_columnconfigure(0, weight=1)
        actions.grid_columnconfigure(1, weight=1)
        actions.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(actions, text="Acciones", font=ctk.CTkFont(size=18, weight="bold"), anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12)
        )

        status_box = ctk.CTkFrame(actions, corner_radius=8, fg_color=("#EEF2F7", "#292929"))
        status_box.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(0, 14))
        status_box.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(status_box, text="Estado", anchor="w", text_color=("#64748B", "#A7AFBD")).grid(
            row=0, column=0, sticky="ew", padx=18, pady=(14, 2)
        )
        self.operation_status_label = ctk.CTkLabel(
            status_box,
            textvariable=self.status_var,
            anchor="w",
            justify="left",
            wraplength=420,
        )
        self.operation_status_label.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))

        self.apply_button = ctk.CTkButton(
            actions,
            text="Aplicar Color",
            height=46,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._apply_color,
        )
        self.apply_button.grid(row=2, column=0, sticky="ew", padx=(0, 8))

        self.restore_button = ctk.CTkButton(
            actions,
            text="Restaurar",
            height=46,
            fg_color="transparent",
            border_width=1,
            command=self._restore_folder,
        )
        self.restore_button.grid(row=2, column=1, sticky="ew", padx=(8, 0))

    def _build_color_panel(self, parent: ctk.CTkFrame) -> None:
        ctk.CTkLabel(parent, text="Color seleccionado", font=ctk.CTkFont(size=18, weight="bold"), anchor="w").grid(
            row=0, column=0, sticky="ew", padx=22, pady=(22, 10)
        )

        current = ctk.CTkFrame(parent, fg_color="transparent")
        current.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 14))
        current.grid_columnconfigure(1, weight=1)
        self.current_color_swatch = ctk.CTkFrame(current, width=42, height=42, corner_radius=8, fg_color=self.hex_color_var.get())
        self.current_color_swatch.grid(row=0, column=0, padx=(0, 12))
        self.current_color_swatch.grid_propagate(False)
        ctk.CTkLabel(current, textvariable=self.selected_color_label_var, anchor="w", font=ctk.CTkFont(weight="bold")).grid(
            row=0, column=1, sticky="ew"
        )

        palette = ctk.CTkFrame(parent, fg_color="transparent")
        palette.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 14))
        for index, color in enumerate(self.PRESET_COLORS):
            palette.grid_columnconfigure(index % 6, weight=1)
            swatch = ctk.CTkButton(
                palette,
                text="",
                width=34,
                height=34,
                corner_radius=8,
                fg_color=color,
                hover_color=color,
                command=lambda selected=color: self._select_color(selected),
            )
            swatch.grid(row=index // 6, column=index % 6, sticky="ew", padx=4, pady=4)

        hex_row = ctk.CTkFrame(parent, fg_color="transparent")
        hex_row.grid(row=3, column=0, sticky="ew", padx=22, pady=(0, 10))
        hex_row.grid_columnconfigure(0, weight=1)
        self.hex_entry = ctk.CTkEntry(hex_row, textvariable=self.hex_color_var, height=38)
        self.hex_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.hex_entry.bind("<KeyRelease>", lambda _event: self._on_hex_changed())
        ctk.CTkButton(hex_row, text="Usar HEX", width=96, command=self._on_hex_changed).grid(row=0, column=1)

        self.preview_label = ctk.CTkLabel(parent, text="")
        self.preview_label.grid(row=4, column=0, sticky="n", padx=22, pady=(8, 10))

        recent_label = ctk.CTkLabel(parent, text="Recientes", anchor="w", text_color=("#64748B", "#A7AFBD"))
        recent_label.grid(row=6, column=0, sticky="ew", padx=22, pady=(4, 6))
        self.recent_colors_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.recent_colors_frame.grid(row=7, column=0, sticky="ew", padx=18, pady=(0, 20))
        self._render_recent_colors(self.recent_colors_frame)

    def _build_history(self) -> None:
        self._build_header("Historial", "Reutiliza carpetas y colores sin guardar datos innecesarios.")
        frame = ctk.CTkScrollableFrame(self.content, corner_radius=8)
        frame.grid(row=1, column=0, sticky="nsew", padx=32, pady=(12, 30))
        frame.grid_columnconfigure(0, weight=1)

        if not self.app_state.history:
            ctk.CTkLabel(frame, text="Todavia no hay carpetas en el historial.", text_color=("#64748B", "#A7AFBD")).grid(
                row=0, column=0, sticky="ew", padx=18, pady=18
            )
            return

        for index, entry in enumerate(self.app_state.history):
            row = ctk.CTkFrame(frame, corner_radius=8, fg_color=("#F8FAFC", "#262626"))
            row.grid(row=index, column=0, sticky="ew", padx=10, pady=6)
            row.grid_columnconfigure(1, weight=1)

            swatch = ctk.CTkFrame(row, width=28, height=28, corner_radius=7, fg_color=entry.color)
            swatch.grid(row=0, column=0, padx=14, pady=14)
            swatch.grid_propagate(False)

            text = ctk.CTkFrame(row, fg_color="transparent")
            text.grid(row=0, column=1, sticky="ew", pady=10)
            text.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(text, text=entry.name, font=ctk.CTkFont(weight="bold"), anchor="w").grid(row=0, column=0, sticky="ew")
            ctk.CTkLabel(text, text=entry.path, text_color=("#64748B", "#A7AFBD"), anchor="w").grid(row=1, column=0, sticky="ew")

            ctk.CTkButton(row, text="Usar", width=74, command=lambda item=entry: self._load_history_entry(item)).grid(
                row=0, column=2, padx=(8, 4), pady=12
            )
            ctk.CTkButton(row, text="Abrir", width=74, fg_color="transparent", border_width=1, command=lambda item=entry: self._open_path(item.path)).grid(
                row=0, column=3, padx=(4, 14), pady=12
            )

        ctk.CTkButton(frame, text="Limpiar historial", fg_color="transparent", border_width=1, command=self._clear_history).grid(
            row=len(self.app_state.history), column=0, sticky="e", padx=10, pady=(14, 10)
        )

    def _build_colors(self) -> None:
        self._build_header("Colores", "Paleta visual y colores recientes para repetir estilos rapidamente.")
        frame = ctk.CTkFrame(self.content, corner_radius=8)
        frame.grid(row=1, column=0, sticky="nsew", padx=32, pady=(12, 30))
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_columnconfigure(1, weight=1)
        self._build_color_panel(frame)

    def _build_icons(self) -> None:
        self._build_header("Iconos", "Carril avanzado para usar .ico personalizados sin abandonar el flujo de color.")
        frame = ctk.CTkFrame(self.content, corner_radius=8)
        frame.grid(row=1, column=0, sticky="nsew", padx=32, pady=(12, 30))
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(frame, text="Icono personalizado", font=ctk.CTkFont(size=18, weight="bold"), anchor="w").grid(
            row=0, column=0, sticky="ew", padx=22, pady=(22, 8)
        )
        ctk.CTkLabel(
            frame,
            text="Puedes seleccionar un .ico y aplicarlo a la carpeta actual. El modo principal de color generado sigue disponible.",
            text_color=("#64748B", "#A7AFBD"),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 18))

        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 14))
        row.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(row, textvariable=self.custom_icon_path_var, state="readonly", height=38).grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkButton(row, text="Importar .ico", width=120, command=self._browse_custom_icon).grid(row=0, column=1)

        ctk.CTkButton(frame, text="Aplicar icono personalizado", height=44, command=self._apply_custom_icon).grid(
            row=3, column=0, sticky="ew", padx=22, pady=(4, 22)
        )

    def _build_settings(self) -> None:
        self._build_header("Configuracion", "Preferencias locales simples, listas para evolucionar con el producto.")
        frame = ctk.CTkFrame(self.content, corner_radius=8)
        frame.grid(row=1, column=0, sticky="nsew", padx=32, pady=(12, 30))
        frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(frame, text="Tema", anchor="w").grid(row=0, column=0, sticky="w", padx=22, pady=(24, 12))
        theme = ctk.CTkSegmentedButton(frame, values=["dark", "light", "system"], command=self._set_theme)
        theme.set(self.app_state.settings.appearance_mode)
        theme.grid(row=0, column=1, sticky="ew", padx=22, pady=(24, 12))

        ctk.CTkLabel(frame, text="Escala", anchor="w").grid(row=1, column=0, sticky="w", padx=22, pady=12)
        scale = ctk.CTkOptionMenu(frame, values=["90%", "100%", "110%", "125%"], command=self._set_scale)
        scale.set(self.app_state.settings.ui_scale)
        scale.grid(row=1, column=1, sticky="ew", padx=22, pady=12)

        drag = ctk.CTkCheckBox(frame, text="Habilitar Drag & Drop", command=self._toggle_drag_drop)
        if self.app_state.settings.enable_drag_drop:
            drag.select()
        drag.grid(row=2, column=0, columnspan=2, sticky="w", padx=22, pady=12)

        remember = ctk.CTkCheckBox(frame, text="Recordar historial de carpetas", command=self._toggle_history)
        if self.app_state.settings.remember_history:
            remember.select()
        remember.grid(row=3, column=0, columnspan=2, sticky="w", padx=22, pady=12)

        ctk.CTkLabel(frame, text="Maximo historial", anchor="w").grid(row=4, column=0, sticky="w", padx=22, pady=12)
        max_history = ctk.CTkOptionMenu(frame, values=["10", "20", "30", "50"], command=self._set_max_history)
        max_history.set(str(self.app_state.settings.max_history_items or DEFAULT_MAX_HISTORY))
        max_history.grid(row=4, column=1, sticky="ew", padx=22, pady=12)

        ctk.CTkLabel(frame, text="Datos locales", anchor="w").grid(row=5, column=0, sticky="w", padx=22, pady=12)
        ctk.CTkLabel(frame, text=str(self.app_state.state_path), text_color=("#64748B", "#A7AFBD"), anchor="w").grid(
            row=5, column=1, sticky="ew", padx=22, pady=12
        )

    def _build_about(self) -> None:
        self._build_header("Acerca de", "Carpet Color prepara carpetas visuales sin pedir iconos manuales.")
        frame = ctk.CTkFrame(self.content, corner_radius=8)
        frame.grid(row=1, column=0, sticky="nsew", padx=32, pady=(12, 30))
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            frame,
            text="Version de desarrollo\nPython + CustomTkinter + Pillow\nPreparado para empaquetado con PyInstaller/MSIX.",
            justify="left",
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=22, pady=22)

    def _register_drop_target(self) -> None:
        if not getattr(self, "drop_area", None) or not TkinterDnD or not DND_FILES:
            return
        if not self.app_state.settings.enable_drag_drop:
            return
        self.drop_area.drop_target_register(DND_FILES)
        self.drop_area.dnd_bind("<<Drop>>", self._handle_drop)

    def _handle_drop(self, event) -> None:
        paths = self.tk.splitlist(event.data)
        if paths:
            self._set_folder(paths[0])

    def _browse_folder(self) -> None:
        folder = filedialog.askdirectory(title="Selecciona la carpeta a modificar")
        if folder:
            self._set_folder(folder)

    def _set_folder(self, folder: str) -> None:
        candidate = Path(folder)
        if candidate.is_dir():
            resolved = candidate.resolve()
            self.folder_path_var.set(str(resolved))
            self.folder_name_var.set(resolved.name or str(resolved))
            self.folder_status_var.set("Lista")
            self.status_var.set("Carpeta lista. Revisa la vista previa y aplica cuando quieras.")
        else:
            self.status_var.set("Solo se pueden seleccionar carpetas.")

    def _select_color(self, color: str) -> None:
        self.hex_color_var.set(color)
        self._refresh_color_ui()

    def _on_hex_changed(self) -> None:
        self._refresh_color_ui()

    def _refresh_color_ui(self) -> None:
        try:
            color = normalize_hex_color(self.hex_color_var.get())
            self.hex_color_var.set(color)
            self.selected_color_label_var.set(color)
            if self._widget_exists("current_color_swatch"):
                self.current_color_swatch.configure(fg_color=color)
            self._refresh_preview()
        except IconGenerationError:
            self.selected_color_label_var.set("HEX invalido")
            if self._widget_exists("preview_label"):
                self.preview_label.configure(image=None, text="HEX invalido")

    def _refresh_preview(self) -> None:
        if not self._widget_exists("preview_label"):
            return
        try:
            with FolderIconGenerator.load_base_image() as base_image:
                preview = FolderIconGenerator._tint(base_image, self.hex_color_var.get())
            self.preview_image = ctk.CTkImage(preview, size=(self.preview_size, self.preview_size))
            self.preview_label.configure(image=self.preview_image, text="")
        except (OSError, IconGenerationError, ValueError):
            self.preview_label.configure(image=None, text="No se pudo cargar la vista previa")

    def _render_recent_colors(self, parent: ctk.CTkFrame) -> None:
        for widget in parent.winfo_children():
            widget.destroy()
        colors = self.app_state.recent_colors or [self.hex_color_var.get()]
        for index, color in enumerate(colors[:8]):
            parent.grid_columnconfigure(index, weight=1)
            ctk.CTkButton(
                parent,
                text="",
                width=30,
                height=30,
                corner_radius=8,
                fg_color=color,
                hover_color=color,
                command=lambda selected=color: self._select_color(selected),
            ).grid(row=0, column=index, sticky="ew", padx=4, pady=4)

    def _apply_color(self) -> None:
        self._set_busy(True, "Generando icono...")
        self.update_idletasks()
        self.status_var.set("Aplicando cambios de Windows...")
        result = FolderManager.apply_color(self.folder_path_var.get(), self.hex_color_var.get())
        self._set_busy(False)

        if result.success and result.folder_path:
            self.app_state.record_color_application(result.folder_path, self.hex_color_var.get())
            self.status_var.set("Color aplicado correctamente.")
            self._refresh_color_ui()
            messagebox.showinfo("Color aplicado", result.message)
            return

        self.status_var.set(result.error or result.message)
        messagebox.showerror("No se pudo aplicar", self._compose_error_message(result.message, result.error))

    def _restore_folder(self) -> None:
        result = FolderManager.restore_folder(self.folder_path_var.get())
        if result.success:
            self.status_var.set("Carpeta restaurada correctamente.")
            messagebox.showinfo("Carpeta restaurada", result.message)
            return
        self.status_var.set(result.error or result.message)
        messagebox.showerror("No se pudo restaurar", self._compose_error_message(result.message, result.error))

    def _browse_custom_icon(self) -> None:
        icon = filedialog.askopenfilename(title="Selecciona un icono", filetypes=[("Iconos", "*.ico")])
        if icon:
            self.custom_icon_path_var.set(icon)

    def _apply_custom_icon(self) -> None:
        result = FolderManager.apply_custom_icon(self.folder_path_var.get(), self.custom_icon_path_var.get())
        if result.success and result.folder_path:
            self.app_state.record_color_application(result.folder_path, self.hex_color_var.get(), icon_type="custom_ico")
            self.status_var.set("Icono personalizado aplicado correctamente.")
            messagebox.showinfo("Icono aplicado", result.message)
            return
        messagebox.showerror("No se pudo aplicar", self._compose_error_message(result.message, result.error))

    def _load_history_entry(self, entry) -> None:
        self.folder_path_var.set(entry.path)
        self.folder_name_var.set(entry.name)
        self.hex_color_var.set(entry.color)
        self._refresh_color_ui()
        self._show_section("Inicio")
        self.status_var.set("Entrada del historial cargada. Puedes reaplicar el color.")

    def _open_path(self, path: str) -> None:
        if Path(path).exists():
            os.startfile(path)
        else:
            self.status_var.set("La carpeta del historial ya no existe.")

    def _copy_path(self) -> None:
        path = self.folder_path_var.get()
        if not path:
            self.status_var.set("No hay ruta para copiar.")
            return
        self.clipboard_clear()
        self.clipboard_append(path)
        self.status_var.set("Ruta copiada al portapapeles.")

    def _clear_history(self) -> None:
        if messagebox.askyesno("Limpiar historial", "¿Quieres eliminar el historial local de Carpet Color?"):
            self.app_state.clear_history()
            self._show_section("Historial")

    def _set_theme(self, value: str) -> None:
        self.app_state.settings.appearance_mode = value
        ctk.set_appearance_mode(value)
        self.app_state.save()

    def _set_scale(self, value: str) -> None:
        self.app_state.settings.ui_scale = value
        ctk.set_widget_scaling(self._scale_value(value))
        self.app_state.save()
        self.after_idle(self._refresh_responsive_layout)

    def _toggle_drag_drop(self) -> None:
        self.app_state.settings.enable_drag_drop = not self.app_state.settings.enable_drag_drop
        self.app_state.save()

    def _toggle_history(self) -> None:
        self.app_state.settings.remember_history = not self.app_state.settings.remember_history
        self.app_state.save()

    def _set_max_history(self, value: str) -> None:
        self.app_state.settings.max_history_items = int(value)
        self.app_state.history = self.app_state.history[: self.app_state.settings.max_history_items]
        self.app_state.save()

    def _set_busy(self, busy: bool, message: str | None = None) -> None:
        state = "disabled" if busy else "normal"
        for name in ("apply_button", "restore_button"):
            if self._widget_exists(name):
                getattr(self, name).configure(state=state)
        if message:
            self.status_var.set(message)

    def _schedule_resize_refresh(self, _event=None) -> None:
        if self.resize_after_id:
            self.after_cancel(self.resize_after_id)
        self.resize_after_id = self.after(60, self._refresh_responsive_layout)

    def _refresh_responsive_layout(self) -> None:
        self.resize_after_id = None
        width = max(self.content.winfo_width(), 1)
        if self.current_section in {"Inicio", "Colores"} and self._widget_exists("preview_label"):
            self.preview_size = max(150, min(260, int(width * 0.19)))
            self._refresh_preview()
        if self._widget_exists("operation_status_label"):
            self.operation_status_label.configure(wraplength=max(280, int(width * 0.42)))
        if self._widget_exists("folder_path_label"):
            self.folder_path_label.configure(wraplength=max(280, int(width * 0.48)))

    def _widget_exists(self, attribute_name: str) -> bool:
        widget = getattr(self, attribute_name, None)
        return bool(widget and widget.winfo_exists())

    @staticmethod
    def _scale_value(value: str) -> float:
        return int(value.rstrip("%")) / 100

    @staticmethod
    def _compose_error_message(message: str, error: str | None) -> str:
        if not error:
            return message
        return f"{message}\n\nDetalle: {error}"
