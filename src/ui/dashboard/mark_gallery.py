"""Inline artwork and ink controls for the home canvas."""

from pathlib import Path
from tkinter import filedialog

from src.core.symbols import EMOJIS, SYMBOLS, emoji_image, import_symbol, visible_artwork
from src.core.icon_generator import normalize_hex_color


INKS = ("#FFFFFF", "#0B1437", "#EF4444", "#F97316", "#FDE047", "#84CC16",
        "#14B8A6", "#0EA5E9", "#6366F1", "#8B5CF6", "#F472B6", "#D4AF37")


class MarkGallery:
    def gallery(self, y):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        cols = min(12, max(4, int((w-32)/68)))
        cell = (w-32)/cols
        rows = (len(EMOJIS)+cols-1)//cols
        ink_rows = (len(INKS)+cols-1)//cols
        image_rows = max(1, (len(self.app_state.images)+cols-1)//cols)
        height = 145 + 42*ink_rows + 56*rows + 80*image_rows
        b.rect(x, y, w, height, t["card"], 8, t["line"])
        x += 16
        w -= 32
        b.label(x, y+27, self.tr("Symbol color", "Color del símbolo"), 16, bold=True)
        self.ink_field.configure(bg=t["inset"], fg=t["text"], insertbackground=t["text"],
                                 highlightbackground=t["line"], highlightcolor=t["accent"],
                                 font=(self.family, -b.px(14)))
        b.create_window(b.px(x+w-50), b.px(y+27), window=self.ink_field, width=b.px(100), height=b.px(30))
        y += 50
        for i, ink in enumerate(INKS):
            a = x+i%cols*cell
            top = y+i//cols*42
            key = f"ink{i}"
            b.button(key, a+3, top, cell-6, 34, "", lambda value=ink: self.set_ink(value),
                     fill=ink, hint=ink, active=ink == self.settings.symbol_color)
            if ink == self.settings.symbol_color:
                b.check(a+cell/2, top+17, ink, key)
        y += 42*ink_rows
        b.label(x, y+19, "Emojis", 16, bold=True)
        y += 40
        for i, character in enumerate(EMOJIS):
            mark = emoji_image(character)
            a, top = x+i%cols*cell, y+i//cols*56
            key = f"face{i}"
            b.button(key, a+3, top, cell-6, 50, "", lambda value=mark: self.set_emoji(value),
                     active=mark == self.emoji, hint=character)
            b.picture(a+cell/2, top+25, visible_artwork(mark), 34, tag=key)
        y += 56*rows
        b.label(x, y+23, self.tr("Images", "Imágenes"), 16, bold=True)
        b.button("import_image", x+w-146, y+5, 146, 36, self.tr("Add image", "Agregar imagen"),
                 self.add_image, primary=True, size=13, hint="PNG · JPEG · WebP")
        y += 50
        library = self.app_state.images
        if not library:
            b.label(x, y+16, self.tr("Choose a PNG, JPG or WebP image to reuse it here.",
                                     "Elige una imagen PNG, JPG o WebP para reutilizarla aquí."),
                    14, t["muted"], anchor="nw", width=w)
        for i, mark in enumerate(sorted(library, key=library.get, reverse=True)):
            a, top = x+i%cols*cell, y+i//cols*80
            key = f"image{i}"
            b.button(key, a+3, top, cell-6, 68, "", lambda value=mark: self.set_emoji(value),
                     active=mark == self.emoji, hint=self.tr("Use image", "Usar imagen"))
            image = visible_artwork(mark)
            scale = min(44/max(image.size), (cell-14)/image.width)
            b.picture(a+cell/2, top+28, image, image.width*scale, image.height*scale, tag=key)
            b.label(a+cell/2, top+57, str(library[mark])+" ×", 12, anchor="center", tag=key)
            b.button(f"remove_image{i}", a+cell-25, top+2, 22, 22, "×",
                     lambda value=mark: self.remove_image(value), hint=self.tr("Remove from library", "Quitar de la galería"))
        return y+80*image_rows+5

    def set_ink(self, value):
        try:
            color = normalize_hex_color(value)
        except ValueError:
            self.notify(self.tr("Enter a six-digit HEX color.", "Escribe un color HEX de seis dígitos."), "error")
            return
        self.settings.symbol_color = color
        self.ink_field.delete(0, "end")
        self.ink_field.insert(0, color)
        self.save()
        if self.symbol_id in SYMBOLS:
            self.set_emoji(self.symbol_id)
        else:
            self.draw()

    def remove_image(self, mark):
        del self.app_state.images[mark]
        self.save()
        self.draw()

    def add_image(self):
        path = filedialog.askopenfilename(parent=self, title=self.tr("Add image", "Agregar imagen"),
                                          filetypes=[("PNG, JPEG, WebP", "*.png *.jpg *.jpeg *.webp")])
        if not path:
            return
        try:
            mark = import_symbol(Path(path))
        except (ValueError, OSError, Image.DecompressionBombError):
            self.notify(self.tr("Use a still PNG, JPEG or WebP up to 8 MiB and 4096 px.",
                                "Usa PNG, JPEG o WebP estático de hasta 8 MiB y 4096 px."), "error")
            return
        try:
            self.app_state.remember_image(mark)
        except ValueError:
            self.notify(self.tr("Remove an image to free a slot.", "Quita una imagen para liberar un espacio."), "error")
            return
        self.save()
        self.set_emoji(mark)
