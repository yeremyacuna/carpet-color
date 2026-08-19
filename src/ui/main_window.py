from __future__ import annotations

from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

from src.core.folder_manager import FolderManager
from src.core.icon_generator import FolderIconGenerator, IconGenerationError, resource_path

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = None
    TkinterDnD = None


class MainWindow(ctk.CTk, TkinterDnD.DnDWrapper if TkinterDnD else object):
    """Main application window."""

    COLORS = (
        "#F97316",
        "#FACC15",
        "#22C55E",
        "#14B8A6",
        "#3B82F6",
        "#6366F1",
        "#A855F7",
        "#EC4899",
        "#EF4444",
        "#64748B",
    )

    def __init__(self):
        super().__init__()
        if TkinterDnD:
            self.TkdndVersion = TkinterDnD._require(self)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Carpet Color")
        self.geometry("1040x680")
        self.minsize(880, 560)
        self.resizable(True, True)

        self.folder_path_var = ctk.StringVar()
        self.hex_color_var = ctk.StringVar(value="#3B82F6")
        self.status_var = ctk.StringVar(value="Selecciona una carpeta para comenzar.")
        self.dnd_status_var = ctk.StringVar(
            value="Arrastra aqui una carpeta desde Windows Explorer."
            if TkinterDnD
            else "Drag & Drop no esta disponible. Usa el boton Explorar."
        )
        self.preview_image = None

        self._build_layout()
        self._register_drop_target()
        self._refresh_preview()

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, minsize=240, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, corner_radius=0, fg_color=("#F3F4F6", "#171717"))
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(7, weight=1)

        self.brand_label = ctk.CTkLabel(
            self.sidebar,
            text="Carpet Color",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        self.brand_label.grid(row=0, column=0, sticky="ew", padx=24, pady=(28, 8))

        self.subtitle_label = ctk.CTkLabel(
            self.sidebar,
            text="Iconos de carpeta para Windows 11",
            text_color=("#5B6472", "#A7AFBD"),
            anchor="w",
            wraplength=180,
        )
        self.subtitle_label.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 28))

        self.theme_label = ctk.CTkLabel(self.sidebar, text="Tema", anchor="w")
        self.theme_label.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 8))

        self.theme_selector = ctk.CTkSegmentedButton(
            self.sidebar,
            values=["Oscuro", "Claro"],
            command=self._set_theme,
        )
        self.theme_selector.set("Oscuro")
        self.theme_selector.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 24))

        self.scale_label = ctk.CTkLabel(self.sidebar, text="Escala", anchor="w")
        self.scale_label.grid(row=4, column=0, sticky="ew", padx=24, pady=(0, 8))

        self.scale_selector = ctk.CTkOptionMenu(
            self.sidebar,
            values=["90%", "100%", "110%", "125%"],
            command=self._set_scale,
        )
        self.scale_selector.set("100%")
        self.scale_selector.grid(row=5, column=0, sticky="ew", padx=24, pady=(0, 24))

        self.restore_button = ctk.CTkButton(
            self.sidebar,
            text="Restaurar carpeta",
            fg_color="transparent",
            border_width=1,
            text_color=("#111827", "#F9FAFB"),
            command=self._restore_folder,
        )
        self.restore_button.grid(row=6, column=0, sticky="ew", padx=24, pady=(0, 12))

        self.main = ctk.CTkFrame(self, corner_radius=0, fg_color=("#FFFFFF", "#202020"))
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self.main, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=34, pady=(28, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Cambiar color de carpeta",
            font=ctk.CTkFont(size=28, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            header,
            text="Elige una carpeta, selecciona un color y aplica un icono generado automaticamente.",
            text_color=("#5B6472", "#A7AFBD"),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(6, 0))

        content = ctk.CTkFrame(self.main, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=34, pady=20)
        content.grid_columnconfigure(0, weight=3, uniform="content")
        content.grid_columnconfigure(1, weight=2, uniform="content")
        content.grid_rowconfigure(0, weight=1)

        left_panel = ctk.CTkFrame(content, corner_radius=8)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        left_panel.grid_columnconfigure(0, weight=1)
        left_panel.grid_rowconfigure(0, weight=1)

        self.drop_area = ctk.CTkFrame(
            left_panel,
            corner_radius=8,
            border_width=2,
            border_color=("#CBD5E1", "#3F3F46"),
            fg_color=("#F8FAFC", "#262626"),
        )
        self.drop_area.grid(row=0, column=0, sticky="nsew", padx=22, pady=22)
        self.drop_area.grid_columnconfigure(0, weight=1)
        self.drop_area.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self.drop_area,
            text="Carpeta destino",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, padx=22, pady=(28, 8), sticky="ew")

        self.folder_entry = ctk.CTkEntry(
            self.drop_area,
            textvariable=self.folder_path_var,
            state="readonly",
            height=42,
        )
        self.folder_entry.grid(row=1, column=0, padx=28, pady=(8, 14), sticky="ew")

        ctk.CTkLabel(
            self.drop_area,
            textvariable=self.dnd_status_var,
            text_color=("#64748B", "#A7AFBD"),
            wraplength=430,
        ).grid(row=2, column=0, padx=28, pady=(0, 16), sticky="ew")

        browse_button = ctk.CTkButton(
            self.drop_area,
            text="Explorar carpeta",
            height=38,
            command=self._browse_folder,
        )
        browse_button.grid(row=3, column=0, padx=28, pady=(0, 28), sticky="ew")

        right_panel = ctk.CTkFrame(content, corner_radius=8)
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.grid_columnconfigure(0, weight=1)
        right_panel.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(
            right_panel,
            text="Color",
            font=ctk.CTkFont(size=18, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=22, pady=(22, 12))

        palette = ctk.CTkFrame(right_panel, fg_color="transparent")
        palette.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 14))
        for index, color in enumerate(self.COLORS):
            palette.grid_columnconfigure(index % 5, weight=1)
            swatch = ctk.CTkButton(
                palette,
                text="",
                width=44,
                height=34,
                corner_radius=8,
                fg_color=color,
                hover_color=color,
                command=lambda selected=color: self._select_color(selected),
            )
            swatch.grid(row=index // 5, column=index % 5, padx=4, pady=4, sticky="ew")

        hex_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        hex_frame.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 16))
        hex_frame.grid_columnconfigure(0, weight=1)

        self.hex_entry = ctk.CTkEntry(hex_frame, textvariable=self.hex_color_var, height=40)
        self.hex_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.hex_entry.bind("<KeyRelease>", lambda _event: self._refresh_preview())

        ctk.CTkButton(hex_frame, text="Vista previa", width=110, command=self._refresh_preview).grid(
            row=0, column=1, sticky="e"
        )

        self.preview_label = ctk.CTkLabel(right_panel, text="")
        self.preview_label.grid(row=3, column=0, padx=22, pady=(6, 16))

        self.apply_button = ctk.CTkButton(
            right_panel,
            text="Aplicar Color",
            height=48,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._apply_color,
        )
        self.apply_button.grid(row=5, column=0, sticky="ew", padx=22, pady=(0, 12))

        self.status_label = ctk.CTkLabel(
            right_panel,
            textvariable=self.status_var,
            text_color=("#475569", "#D1D5DB"),
            wraplength=320,
        )
        self.status_label.grid(row=6, column=0, sticky="ew", padx=22, pady=(0, 22))

    def _register_drop_target(self) -> None:
        if not TkinterDnD or not DND_FILES:
            return
        self.drop_area.drop_target_register(DND_FILES)
        self.drop_area.dnd_bind("<<Drop>>", self._handle_drop)

    def _handle_drop(self, event) -> None:
        paths = self.tk.splitlist(event.data)
        if not paths:
            return

        candidate = Path(paths[0])
        if candidate.is_dir():
            self.folder_path_var.set(str(candidate.resolve()))
            self.status_var.set("Carpeta lista. Selecciona un color y aplica el cambio.")
        else:
            self.status_var.set("Solo se pueden arrastrar carpetas.")

    def _browse_folder(self) -> None:
        folder = filedialog.askdirectory(title="Selecciona la carpeta a modificar")
        if folder:
            self.folder_path_var.set(folder)
            self.status_var.set("Carpeta lista. Selecciona un color y aplica el cambio.")

    def _select_color(self, color: str) -> None:
        self.hex_color_var.set(color)
        self._refresh_preview()

    def _refresh_preview(self) -> None:
        try:
            with Image.open(resource_path("assets/base_folder.png")).convert("RGBA") as base_image:
                preview = FolderIconGenerator._tint(base_image, self.hex_color_var.get())
            self.preview_image = ctk.CTkImage(preview, size=(190, 190))
            self.preview_label.configure(image=self.preview_image, text="")
        except (OSError, IconGenerationError, ValueError):
            self.preview_label.configure(image=None, text="HEX invalido")

    def _apply_color(self) -> None:
        self._set_busy(True)
        self.status_var.set("Generando icono y aplicando cambios...")
        self.update_idletasks()

        result = FolderManager.apply_color(self.folder_path_var.get(), self.hex_color_var.get())
        self._set_busy(False)

        if result.success:
            self.status_var.set(result.message)
            messagebox.showinfo("Color aplicado", result.message)
            return

        self.status_var.set(result.error or result.message)
        messagebox.showerror("No se pudo aplicar", f"{result.message}\n\n{result.error or ''}".strip())

    def _restore_folder(self) -> None:
        if not self.folder_path_var.get():
            messagebox.showwarning("Selecciona una carpeta", "Primero selecciona la carpeta que quieres restaurar.")
            return

        result = FolderManager.restore_folder(self.folder_path_var.get())
        if result.success:
            self.status_var.set(result.message)
            messagebox.showinfo("Carpeta restaurada", result.message)
            return

        self.status_var.set(result.error or result.message)
        messagebox.showerror("No se pudo restaurar", f"{result.message}\n\n{result.error or ''}".strip())

    def _set_theme(self, value: str) -> None:
        ctk.set_appearance_mode("light" if value == "Claro" else "dark")

    def _set_scale(self, value: str) -> None:
        ctk.set_widget_scaling(int(value.rstrip("%")) / 100)

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.apply_button.configure(state=state)
        self.restore_button.configure(state=state)
