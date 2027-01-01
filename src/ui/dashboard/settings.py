import sys
from tkinter import messagebox

import customtkinter as ctk

from src.core import integration, menu
from src.core.app_state import SCALE_OPTIONS
from src.ui.shared.theme import RAIL_COLLAPSED, RAIL_WIDTH

class Settings:
    def preferences(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        y = 74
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
                checked = menu.owned_by_current_executable() if self.review else menu.enabled()
            elif field == "startup":
                checked = integration.startup_enabled()
            else:
                checked = getattr(self.settings, field)
            b.rect(x, y, w, 56, t["card"], 14, t["line"])
            b.label(x+16, y+26, title, 15, bold=True)
            state = self.tr("On", "Activo") if checked else self.tr("Off", "Inactivo")
            hint = {
                "enable_drag_drop": self.tr("Drop folders onto Home.", "Suelta carpetas en Inicio."),
                "remember_history": self.tr("Save paths in Recents.", "Guarda las rutas en Recientes."),
                "reduced_motion": self.tr("Limit transitions.", "Reduce las animaciones."),
                "menu": self.tr("Show more options in Explorer.", "Aparece en Mostrar más opciones de Explorer."),
                "startup": self.tr("Open at sign-in.", "Abre Carpet Color al iniciar sesión."),
            }[field]
            if w > 360:
                b.label(x+w-82, y+28, state, 14, t["text"], anchor="e")
            b.switch(field, x+w-68, y+14, checked,
                     lambda f=field, value=not checked: self.preference(f, value), f"{state} · {hint}")
            y += 66
        return y

    def preference(self, field, value):
        try:
            if field in ("menu", "startup") and value:
                prompt = self.tr("Enable the Explorer menu?", "¿Activar el menú de Explorer?") if field == "menu" else (
                    self.tr("Open Carpet Color when you sign in?", "¿Abrir Carpet Color al iniciar sesión?"))
                if not messagebox.askyesno("Carpet Color", prompt, parent=self):
                    return
            if field == "menu":
                menu.configure(value, self.settings.language)
            elif field == "startup":
                integration.set_startup(value)
            else:
                if field == "language" and getattr(sys, "frozen", False) and menu.owned_by_current_executable():
                    menu.configure(True, value)
                setattr(self.settings, field, value)
                if field == "sharp":
                    self.preview_request()
                if field == "check_updates":
                    self.schedule_update(initial=value)
                if field == "appearance_mode":
                    ctk.set_appearance_mode(value)
                if field == "reduced_motion" and value:
                    for job in self.animations.values():
                        self.after_cancel(job)
                    self.animations.clear()
                    self.rail = RAIL_COLLAPSED if self.settings.collapsed else RAIL_WIDTH
                if field == "max_history_items":
                    self.app_state.history = self.app_state.history[:value]
                self.save()
            self.draw()
        except (OSError, ValueError):
            self.notify(self.tr("Check the executable and your account permissions.",
                                "Comprueba el ejecutable y los permisos de tu cuenta."), "error")

    def _set_theme(self, value):
        self.preference("appearance_mode", value.lower())
