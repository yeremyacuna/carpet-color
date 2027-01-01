from datetime import datetime
from pathlib import Path
import os
from tkinter import messagebox

from src.core.folder_manager import FolderManager as F
from src.core.icon_generator import FolderIconGenerator
from src.core.palette import SWATCHES

class Recents:
    def recent_colors(self, y):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        colors = self.app_state.recent_colors
        if not colors:
            return y
        b.label(x, y+16, self.tr("Recent colors", "Colores recientes"), 19, bold=True)
        y += 44
        cols = min(5, max(1, int(w/175)))
        cell = (w+12)/cols
        for i, color in enumerate(colors):
            a, top = x+i%cols*cell, y+i//cols*142
            name = next((self.tr(en, es) for en, es, value in SWATCHES if value == color),
                        self.tr("Custom", "Personalizado"))
            key = f"recent{i}"
            b.button(key, a, top, cell-12, 130, "", lambda c=color: self.use(c), fill=t["card"],
                     hint=self.tr("Use color", "Usar color")+" · "+color)
            mid = a+(cell-12)/2
            b.picture(mid, top+46, FolderIconGenerator.preview(color, size=64), 78, tag=key)
            b.label(mid, top+94, name, 15, bold=True, anchor="center", tag=key)
            b.label(mid, top+115, color, 13, t["muted"], anchor="center", tag=key)
        return y+142*((len(colors)+cols-1)//cols)+10

    def recents(self):
        return self.library(78, favorites=False)

    def library(self, y, favorites):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        entries = self.app_state.favorites if favorites else self.app_state.history
        if not favorites:
            y = self.recent_colors(y)
            if entries or self.app_state.recent_colors:
                b.button("clear", x+w-96, 19, 96, 38, self.tr("Clear", "Borrar"), self.clear_history)
            b.label(x, y+20, self.tr("Folder history", "Historial de carpetas"), 19, bold=True)
            y += 48
            if entries:
                b.label(x, y+12, self.tr("Search by name, path or HEX", "Buscar por nombre, ruta o HEX"),
                        14, t["muted"])
                self.search_field.configure(bg=t["inset"], fg=t["text"], insertbackground=t["text"],
                                            highlightbackground=t["line"], highlightcolor=t["accent"],
                                            font=(self.family, -b.px(15)))
                b.create_window(b.px(x), b.px(y+29), window=self.search_field, anchor="nw",
                                width=b.px(w), height=b.px(34))
                y += 78
                query = self.search_field.get().strip().casefold()
                entries = [item for item in entries if query in
                           f"{item.name} {item.path} {item.color}".casefold()]
                if not entries:
                    b.label(x, y+18, self.tr("No matches", "Sin coincidencias"), 16, t["muted"])
                    return y+42
        if not entries:
            b.rect(x, y, w, 175, t["card"], 16, t["line"])
            disabled = not favorites and not self.settings.remember_history
            title = self.tr("No favorites yet", "Sin favoritos") if favorites else self.tr("No recent folders", "Sin carpetas recientes")
            detail = self.tr("Save a color on Home to reuse it here.", "Guarda un color en Inicio para volver a usarlo.")
            if disabled:
                title = self.tr("History is off", "Historial desactivado")
                detail = self.tr("Save folder paths locally to revisit them here.",
                                 "Guarda las rutas en este equipo para volver a abrir tus carpetas desde aquí.")
            elif not favorites:
                detail = self.tr("Apply a color to a folder to see it here.", "Aplica un color a una carpeta para verla aquí.")
            b.label(x+w/2, y+42, title, 19, bold=True, anchor="center")
            b.label(x+w/2, y+79, detail, 14, t["muted"], anchor="center", width=w-30)
            b.button("empty_action", x+w/2-100, y+115, 200, 38,
                     self.tr("Enable history", "Activar historial") if disabled else self.tr("Home", "Inicio"),
                     lambda: self.preference("remember_history", True) if disabled else self.navigate(0), primary=True)
            return y+175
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
                try:
                    date = datetime.fromisoformat(item.updated_at).astimezone().strftime("%d/%m/%Y · %H:%M")
                    label += "   ·   "+date
                except ValueError:
                    pass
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
        self.symbol_id = self.emoji = emoji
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

    def clear_history(self):
        if messagebox.askyesno(self.tr("Clear history", "Borrar historial"),
                               self.tr("Remove local history only?", "¿Borrar solo el historial local?"), parent=self):
            self.app_state.clear_history()
            self.draw()
