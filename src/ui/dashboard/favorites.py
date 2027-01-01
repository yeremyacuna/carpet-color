from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

from src.core.app_state import MAX_STYLES
from src.core.icon_generator import FolderIconGenerator

class Favorites:
    def save_style(self):
        name = simpledialog.askstring(self.tr("Save style", "Guardar estilo"),
                                      self.tr("Style name", "Nombre del estilo"), parent=self)
        if not name or not name.strip():
            return
        name = name.strip()[:40]
        styles = self.app_state.styles
        if name in styles:
            if not messagebox.askyesno("Carpet Color", self.tr("Replace this style?", "¿Reemplazar este estilo?"),
                                       parent=self):
                return
        elif len(styles) >= MAX_STYLES:
            self.notify(self.tr("Remove a style to save another.", "Quita un estilo para guardar otro."), "error")
            return
        styles[name] = dict(color=self.color, mark=self.emoji, sharp=self.settings.sharp)
        self.save()
        self.notify(self.tr("Style saved in Favorites", "Estilo guardado en Favoritos"), "good")

    def use_style(self, name):
        if self.busy:
            return
        style = self.app_state.styles[name]
        self.settings.sharp = style["sharp"]
        self.save()
        self.use(style["color"], emoji=style["mark"])

    def remove_style(self, name):
        del self.app_state.styles[name]
        keys = self.app_state.style_keys
        self.app_state.style_keys = {key: value for key, value in keys.items() if value != name}
        self.save()
        self.draw()

    def bind_style(self, name):
        keys = self.app_state.style_keys
        digit = simpledialog.askinteger(self.tr("Style shortcut", "Atajo del estilo"),
                                        self.tr("Ctrl + 1–9. Enter 0 to remove.",
                                                "Ctrl + 1–9. Escribe 0 para quitarlo."),
                                        minvalue=0, maxvalue=9, parent=self)
        if digit is None:
            return
        key = str(digit)
        if key in keys and keys[key] != name and not messagebox.askyesno(
                "Carpet Color", self.tr("Replace the shortcut for ", "¿Cambiar el atajo de ")+keys[key]+"?", parent=self):
            return
        self.app_state.style_keys = {k: value for k, value in keys.items() if value != name}
        if digit:
            self.app_state.style_keys[key] = name
        self.save()
        self.draw()

    def transfer_styles(self, exporting):
        chooser = filedialog.asksaveasfilename if exporting else filedialog.askopenfilename
        path = chooser(parent=self, filetypes=[("Color Fold", "*.json")], defaultextension=".json")
        if not path:
            return
        try:
            action = self.app_state.export_styles if exporting else self.app_state.import_styles
            action(Path(path))
            self.draw()
            self.notify(self.tr("Styles exported", "Estilos exportados") if exporting else
                        self.tr("Styles imported", "Estilos importados"), "good")
        except (OSError, ValueError):
            self.notify(self.tr("Check the file, duplicate names and the 32-style limit.",
                                "Revisa el archivo, los nombres repetidos y el límite de 32 estilos."), "error")

    def favorites(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        y = 78
        b.label(x, y+12, self.tr("Saved styles", "Estilos guardados"), 19, bold=True)
        y += 38
        for index, title in enumerate((self.tr("Import styles", "Importar estilos"),
                                        self.tr("Export styles", "Exportar estilos"))):
            b.button(f"transfer{index}", x+index*(w+10)/2, y, (w-10)/2, 36, title,
                     lambda export=bool(index): self.transfer_styles(export), size=13,
                     disabled=bool(index) and not self.app_state.styles)
        y += 48
        if not self.app_state.styles:
            b.label(x, y+12, self.tr("Use Save style on Home to keep a complete design.",
                                    "Usa Guardar estilo en Inicio para conservar un diseño completo."),
                    14, t["muted"], width=w)
            y += 54
        for index, (name, style) in enumerate(self.app_state.styles.items()):
            key = f"style{index}"
            b.button(key, x, y, w, 74, "", lambda value=name: self.use_style(value), hint=name, fill=t["card"])
            image = FolderIconGenerator.preview(style["color"], style["mark"], size=64)
            b.picture(x+40, y+37, image, 58, tag=key)
            b.label(x+80, y+24, name[:max(8, int((w-220)/9))], 15, bold=True, tag=key)
            label = style["color"] + ("  ·  "+self.tr("Sharp", "Nítido") if style["sharp"] else "")
            b.label(x+80, y+49, label, 13, t["muted"], tag=key)
            digit = next((k for k, value in self.app_state.style_keys.items() if value == name), "")
            b.button(f"bind_style{index}", x+w-136, y+19, 82, 36,
                     "Ctrl + "+digit if digit else self.tr("Shortcut", "Atajo"),
                     lambda value=name: self.bind_style(value), size=12)
            b.button(f"remove_style{index}", x+w-46, y+19, 34, 36, "×", lambda value=name: self.remove_style(value),
                     hint=self.tr("Remove style", "Quitar estilo"))
            y += 84
        b.label(x, y+16, self.tr("Favorite colors", "Colores favoritos"), 19, bold=True)
        return self.library(y+42, favorites=True)

    def favorite(self):
        name = simpledialog.askstring(self.tr("Favorite", "Favorito"), self.tr("Color name", "Nombre del color"),
                                      initialvalue=self.app_state.favorites.get(self.color, self.color), parent=self)
        if name and name.strip():
            self.app_state.set_favorite(self.color, name)
            self.notify(self.tr("Favorite saved", "Favorito guardado"), "good")
            self.draw()

    def edit_favorite(self, color):
        self.select(color)
        self.favorite()

    def delete_favorite(self, color):
        self.app_state.set_favorite(color, None)
        self.draw()
