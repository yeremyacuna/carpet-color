"""Keyboard-accessible custom HSV color dialog."""

from __future__ import annotations

import colorsys
import tkinter as tk

import customtkinter as ctk
from PIL import Image, ImageTk

from src.core.icon_generator import FolderIconGenerator
from src.ui.strings import translate


class ColorPicker(tk.Toplevel):
    WIDTH = 248
    HEIGHT = 128

    def __init__(self, owner, color, language, apply):
        super().__init__(owner)
        self.tr = lambda text: translate(language, text)
        self.hue, self.saturation, self.value = colorsys.rgb_to_hsv(
            *(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
        )
        self.apply_color = apply
        self.title(self.tr("Custom color"))
        self.transient(owner)
        self.resizable(False, False)
        self.bind("<Escape>", lambda _event: self.destroy())
        panel = ctk.CTkFrame(self, corner_radius=0)
        panel.pack(fill="both", expand=True)
        ctk.CTkLabel(panel, text=self.tr("Pick saturation and brightness")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(12, 4)
        )
        self.field = tk.Canvas(panel, width=self.WIDTH, height=self.HEIGHT, highlightthickness=1,
                               highlightcolor="#3B82F6", takefocus=True, cursor="crosshair")
        self.field.grid(row=1, column=0, columnspan=2, padx=16)
        self.field.bind("<Button-1>", self._pick)
        self.field.bind("<B1-Motion>", self._pick)
        for key, dx, dy in (("Left", -0.04, 0), ("Right", 0.04, 0), ("Up", 0, 0.04), ("Down", 0, -0.04)):
            self.field.bind(f"<{key}>", lambda _event, x=dx, y=dy: self._nudge(x, y))
        self.slider = ctk.CTkSlider(panel, from_=0, to=1, command=self._hue)
        ctk.CTkLabel(panel, text=self.tr("Hue")).grid(row=2, column=0, padx=16, sticky="w")
        self.slider.grid(row=2, column=1, padx=16, pady=10, sticky="ew")
        self.slider.set(self.hue)
        self.swatch = ctk.CTkLabel(panel, text="")
        self.swatch.grid(row=3, column=0, columnspan=2, padx=16, pady=4, sticky="ew")
        self.preview = ctk.CTkLabel(panel, text="")
        self.preview.grid(row=4, column=0, columnspan=2)
        self._preview_job = None
        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.grid(row=5, column=0, columnspan=2, sticky="ew", padx=16, pady=14)
        ctk.CTkButton(actions, text=self.tr("Use color"), width=118, command=self._accept).pack(side="left")
        ctk.CTkButton(actions, text=self.tr("Cancel"), width=104, command=self.destroy).pack(side="right")
        self._draw_field()
        self._refresh()
        self.wait_visibility()
        self.grab_set()
        self.field.focus_set()

    def _draw_field(self):
        width, height = self.WIDTH, self.HEIGHT
        rendering = Image.new("RGB", (width, height))
        pixels = []
        for y in range(height):
            value = 1 - y / (height - 1)
            for x in range(width):
                pixels.append(tuple(round(c * 255) for c in colorsys.hsv_to_rgb(self.hue, x / (width - 1), value)))
        rendering.putdata(pixels)
        self.image = ImageTk.PhotoImage(rendering, master=self)
        self.field.delete("all")
        self.field.create_image(0, 0, image=self.image, anchor="nw")

    def _hue(self, value):
        self.hue = value
        self._draw_field()
        self._refresh()

    @staticmethod
    def _clamp(value):
        return max(0, min(1, value))

    def _pick(self, event):
        self.field.focus_set()
        self.saturation = self._clamp(event.x / (self.WIDTH - 1))
        self.value = self._clamp(1 - event.y / (self.HEIGHT - 1))
        self._refresh()

    def _nudge(self, dx, dy):
        self.saturation = self._clamp(self.saturation + dx)
        self.value = self._clamp(self.value + dy)
        self._refresh()

    def _refresh(self):
        x, y = self.saturation * (self.WIDTH - 1), (1 - self.value) * (self.HEIGHT - 1)
        self.field.delete("marker")
        self.field.create_oval(x - 5, y - 5, x + 5, y + 5, width=3, outline="black", tags="marker")
        self.field.create_oval(x - 4, y - 4, x + 4, y + 4, width=1, outline="white", tags="marker")
        rgb = tuple(round(v * 255) for v in colorsys.hsv_to_rgb(self.hue, self.saturation, self.value))
        self.color = "#{:02X}{:02X}{:02X}".format(*rgb)
        self.swatch.configure(text=f"{self.color}   RGB {rgb[0]} · {rgb[1]} · {rgb[2]}", fg_color=self.color,
                              text_color="#0B1437" if sum(v * c for v, c in zip(rgb, (0.21, 0.72, 0.07))) > 145 else "#FFFFFF")
        if self._preview_job is not None:
            self.after_cancel(self._preview_job)
        self._preview_job = self.after(45, self._update_preview)

    def _update_preview(self):
        self._preview_job = None
        try:
            self.folder_image = ctk.CTkImage(FolderIconGenerator.preview(self.color), size=(100, 100))
            self.preview.configure(image=self.folder_image, text="")
        except (OSError, ValueError):
            self.preview.configure(text=self.tr("Picture unavailable"))

    def destroy(self):
        if self._preview_job is not None:
            self.after_cancel(self._preview_job)
            self._preview_job = None
        super().destroy()

    def _accept(self):
        self.apply_color(self.color)
        self.destroy()
