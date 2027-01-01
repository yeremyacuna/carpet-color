"""Live, reversible application appearance editing."""

import json
import os
import subprocess
import tempfile
from pathlib import Path
import colorsys
import tkinter as tk
from tkinter import filedialog

from PIL import ImageEnhance
from src.ui.shared.controls import spectrum

from src.core import appearance, branding
from src.core.icon_generator import normalize_hex_color, resource_path


class Personalization:
    def load_brand(self):
        variant = self.settings.logo
        self.brand = branding.logo(variant)
        try:
            self.icon_path = branding.icon_file(self.app_state.state_path.parent / "icons", variant)
        except OSError:
            self.icon_path = resource_path("assets/icons/carpet-color.ico")
        self.iconbitmap(str(self.icon_path))
        self.window_icons.current = None
        self.after_idle(self.refresh_icons)

    def refresh_icons(self):
        self.window_icons.apply(self, self.icon_path)

    def select_logo(self, variant):
        self.settings.logo = variant
        self.load_brand()
        self.save()
        self.draw()

    def apply_shortcut(self):
        try:
            icon = branding.icon_file(self.app_state.state_path.parent / "icons", self.settings.logo)
            branding.change_shortcut(icon, self.review)
            self.notify(self.tr("Start shortcut updated", "Acceso directo de Inicio actualizado"), "good")
        except (OSError, ValueError, subprocess.SubprocessError):
            self.notify(self.tr("No matching shortcut for this copy", "No hay un acceso directo para esta copia"),
                        "error")

    def load_appearance(self):
        name = "review-appearance.json" if self.app_state.state_path.name == "review-state.json" else "appearance.json"
        self.theme_path = self.app_state.state_path.with_name(name)
        self.saved_theme = None
        self.draft = None
        try:
            self.saved_theme = appearance.load(self.theme_path)
        except (OSError, ValueError):
            pass

    def edit_theme(self, **values):
        self.draft = {**self.draft, **values}
        self.draw()

    def save_theme(self):
        try:
            self.theme_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile("w", dir=self.theme_path.parent, delete=False) as file:
                json.dump(appearance.validate(self.draft), file)
            os.replace(file.name, self.theme_path)
            self.saved_theme = self.draft
            self.notify(self.tr("Appearance saved", "Apariencia guardada"), "good")
        except (OSError, ValueError):
            self.notify(self.tr("Could not save theme", "No se pudo guardar el tema"), "error")

    def edit_color(self, field):
        self.editing_color = field
        color = self.draft["colors"][field]
        self.theme_hsv = colorsys.rgb_to_hsv(*(v/255 for v in bytes.fromhex(color[1:])))
        self.draw()
        top = self.body.bbox(self.body.actions["accept_color"][1])[1]
        self.body.yview_moveto(max(0, top-self.body.px(155))/float(self.body.cget("scrollregion").split()[-1]))

    def set_theme_color(self, color):
        self.edit_theme(colors={**self.draft["colors"], self.editing_color: color})

    def apply_hex(self, event=None):
        try:
            color = normalize_hex_color(self.theme_hex.get())
        except ValueError:
            self.notify(self.tr("Enter six HEX digits", "Escribe seis dígitos HEX"), "error")
            return False
        self.theme_hsv = colorsys.rgb_to_hsv(*(v/255 for v in bytes.fromhex(color[1:])))
        self.set_theme_color(color)
        return True

    def theme_picker(self, y):
        b, t = self.body, self.theme
        x, w = self.left+14, self.content-28
        hue, sat, value = self.theme_hsv
        b.rect(x-14, y, w+28, 215, t["card"], 12, t["line"])
        self.picker = (x, y+12, w, 116)
        b.picture(x+w/2, y+70, ImageEnhance.Brightness(spectrum()).enhance(value), w, 116)
        cx, cy = b.px(x+w*hue), b.px(y+12+116*(1-sat))
        r = b.px(7)
        b.create_oval(cx-r, cy-r, cx+r, cy+r, outline="white", width=3)
        b.create_oval(cx-r-2, cy-r-2, cx+r+2, cy+r+2, outline="#0B1437")
        self.brightness = y+139
        b.picture(x+w/2, self.brightness+9, self.brightness_gradient(hue, sat), w, 18)
        b.rect(x+value*w-4, self.brightness-2, 8, 22, "#FFFFFF", 4, "#0B1437")
        if not hasattr(self, "theme_hex"):
            self.theme_hex = tk.Entry(b, justify="center", relief="flat", highlightthickness=1)
            self.theme_hex.bind("<Return>", self.apply_hex)
            self.theme_hex.bind("<FocusIn>", self.scroll_to_field)
        self.theme_hex.configure(bg=t["inset"], fg=t["text"], insertbackground=t["text"],
                                 highlightbackground=t["line"], highlightcolor=t["accent"],
                                 font=(self.family, -b.px(14)))
        self.theme_hex.delete(0, "end")
        self.theme_hex.insert(0, self.draft["colors"][self.editing_color])
        b.create_window(b.px(x), b.px(y+169), window=self.theme_hex, width=b.px(w*.45),
                        height=b.px(34), anchor="nw")
        b.button("accept_color", x+w*.47, y+169, w*.53, 34, self.tr("Done", "Listo"), self.finish_color,
                 primary=True)
        return y+226

    def finish_color(self):
        if self.apply_hex():
            self.editing_color = None
            self.draw()

    def theme_file(self, export):
        dialog = filedialog.asksaveasfilename if export else filedialog.askopenfilename
        name = dialog(parent=self, defaultextension=".json", filetypes=[("Color Fold", "*.json")])
        if not name:
            return
        try:
            if export:
                appearance.export(Path(name), self.draft)
                self.notify(self.tr("Theme exported", "Tema exportado"), "good")
            else:
                self.draft = appearance.load(Path(name))
                self.draw()
        except (OSError, ValueError):
            self.notify(self.tr("Invalid theme or existing file", "Tema inválido o archivo existente"), "error")

    def personalization(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        y = 76
        b.rect(x, y, w, 208, t["card"], 16, t["line"])
        b.label(x+16, y+24, self.tr("App icon", "Icono de la aplicación"), 16, bold=True)
        cell = (w-26)/4
        for i, (variant, name) in enumerate(zip(branding.VARIANTS, ("Original", self.tr("Light", "Claro"),
                                    self.tr("Dark", "Oscuro"), self.tr("Outline", "Contorno")))):
            a = x+14+cell*i
            key = "logo_"+variant
            b.button(key, a, y+43, cell-5, 111, "", lambda value=variant: self.select_logo(value),
                     active=self.settings.logo == variant, hint=name)
            image = branding.logo(variant)
            edge = min(64, cell-14)
            b.picture(a+(cell-5)/2, y+84, image, edge, edge*image.height/image.width, tag=key)
            b.label(a+(cell-5)/2, y+132, name, 12 if cell < 80 else 14, anchor="center", tag=key)
        b.button("shortcut", x+14, y+164, w-28, 32,
                 self.tr("Update Start shortcut", "Actualizar acceso directo de Inicio"), self.apply_shortcut, size=13)
        y += 220
        b.rect(x, y, w, 108, t["card"], 16, t["line"])
        b.label(x+16, y+24, self.tr("Palettes", "Paletas"), 16, bold=True)
        cell = (w-26)/5
        for i, (name, (_, _, accent)) in enumerate(appearance.PRESETS.items()):
            colors = appearance.preset(name, self.is_dark())
            a = x+14+cell*i
            key = f"preset{i}"
            b.button(key, a, y+43, cell-5, 50, "", lambda value=colors: self.edit_theme(colors=value),
                     hint=name, active=self.draft["colors"] == colors)
            b.rect(a+7, y+51, cell-19, 16, accent, 4, tag=key)
            b.label(a+(cell-5)/2, y+81, name, 13, anchor="center", tag=key)
        y += 120
        b.rect(x, y, w, 96, t["card"], 16, t["line"])
        b.label(x+14, y+23, self.tr("Window background", "Fondo de la ventana"), 16, bold=True)
        current = self.draft["colors"]["bg"]
        b.button("bg", x+w-118, y+7, 104, 34, current, lambda: self.edit_color("bg"), size=12,
                 hint=self.tr("Choose a custom background", "Elegir un fondo personalizado"))
        cell = (w-28)/len(appearance.PRESETS)
        for i, (name, (night, day, _)) in enumerate(appearance.PRESETS.items()):
            value = night if self.is_dark() else day
            key = f"background{i}"
            b.button(key, x+14+cell*i, y+48, cell-5, 34, "",
                     lambda color=value: self.edit_theme(colors={**self.draft["colors"], "bg": color}),
                     fill=value, active=current == value, hint=f"{name} · {value}")
            if value == current:
                b.check(x+14+cell*i+(cell-5)/2, y+65, value, key)
        y += 108
        if self.editing_color == "bg":
            y = self.theme_picker(y)
        titles = (("Surfaces", "Superficies"), ("Cards", "Tarjetas"),
                  ("Text", "Texto"), ("Accent", "Acento"))
        for field, title in zip(appearance.FIELDS[1:], titles):
            color = self.draft["colors"][field]
            b.rect(x, y, w, 48, t["card"], 12, t["line"])
            b.label(x+14, y+24, self.tr(*title), 14, bold=True)
            b.button(field, x+w-116, y+7, 104, 34, color, lambda key=field: self.edit_color(key), size=12)
            b.rect(x+w-109, y+15, 14, 17, color, 4, t["line"], field)
            y += 55
            if self.editing_color == field:
                y = self.theme_picker(y)
        for field, title, yes, no in (
            ("compact", ("Density", "Densidad"), ("Compact", "Compacta"), ("Comfortable", "Cómoda")),
            ("square", ("Corners", "Esquinas"), ("Square", "Rectas"), ("Rounded", "Redondas")),
            ("sync", ("Windows accent", "Acento de Windows"), ("On", "Sí"), ("Off", "No")),
        ):
            b.label(x+14, y+20, self.tr(*title), 14, bold=True)
            value = self.draft[field]
            b.button(field, x+w-116, y+3, 104, 35, self.tr(*(yes if value else no)),
                     lambda key=field: self.edit_theme(**{key: not self.draft[key]}), active=value, size=12)
            y += 46
        b.label(x, y+12, self.tr("Contrast adjusted automatically", "Contraste ajustado automáticamente"),
                12, t["muted"])
        y += 35
        actions = (("save", self.tr("Save", "Guardar"), self.save_theme),
                   ("reset", self.tr("Reset", "Restablecer"), self.reset_theme),
                   ("import", self.tr("Import", "Importar"), lambda: self.theme_file(False)),
                   ("export", self.tr("Export", "Exportar"), lambda: self.theme_file(True)))
        for i, (key, title, action) in enumerate(actions):
            b.button(key, x+(i%2)*(w+8)/2, y+(i//2)*45, (w-8)/2, 39, title, action, primary=i == 0)
        return y+90

    def reset_theme(self):
        self.editing_color = None
        self.draft = {"version": 1, "colors": appearance.preset("Fold", self.is_dark()),
                      "compact": False, "square": False, "sync": False}
        self.draw()
