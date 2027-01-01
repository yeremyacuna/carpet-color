import colorsys
import tkinter as tk
from tkinter import filedialog, simpledialog

import customtkinter as ctk
from PIL import Image, ImageEnhance

from src.core.folder_manager import FolderManager as F
from src.core.icon_generator import EMOJI, FolderIconGenerator, normalize_hex_color
from src.core.palette import SWATCHES
from src.core.symbols import SYMBOLS, visible_artwork, recolor
from src.core.windows_files import identity
from src.ui.shared.controls import blend, spectrum
from src.ui.shared.theme import CARD_GAP

class Home:
    def dashboard(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        wide = w >= 710
        left = round((w-CARD_GAP)/2) if wide else w
        y = 74
        short = not wide and b.winfo_height()/self.scale < 360
        h = 584 if wide else 414 if short else 462
        b.rect(x, y, left, h, t["card"], 20, t["line"])
        pad = 12 if self.appearance_option("compact") else 16
        inner = left-2*pad
        a = x+pad
        b.label(a, y+30, self.tr("Folders", "Carpetas"), 18, bold=True)
        reviewing = len(self.folders) > 1 and not self.busy
        if reviewing:
            b.button("review_batch", a+inner-114, y+13, 114, 34, self.tr("Review", "Revisar lote"),
                     self.review_batch, size=13, hint=self.tr("Check current styles", "Revisar estilos actuales"))
        if inner >= 310 or not wide and not reviewing:
            b.button("sharp", a+90 if wide else a+inner-96, y+13, 96, 34, self.tr("Sharp", "Nítido"),
                     lambda: self.preference("sharp", not self.settings.sharp), active=self.settings.sharp,
                     hint=self.tr("Enhance large icons in Explorer", "Realza los bordes de los iconos grandes"), size=13)
        if wide and not reviewing:
            name = next((self.tr(en, es) for en, es, value in SWATCHES if value == self.color),
                        self.tr("Custom", "Personalizado"))
            b.label(a+inner-32, y+21, name, 13, bold=True, anchor="e")
            b.label(a+inner-32, y+39, self.color, 12, t["muted"], anchor="e")
            b.rect(a+inner-24, y+18, 24, 24, self.color, 6, t["line"])
        drop_h = 242 if wide else 82 if short else 110
        self.drop_area = (a, y+62, inner, drop_h)
        self.drop_shape = b.button("drop", *self.drop_area, "", self.browse, disabled=self.busy,
                                   active=self.drag, hint=self.tr("Choose a folder", "Elegir carpeta"))
        mid = a+inner/2
        if self.folders and self.preview:
            b.picture(mid, y+62+drop_h*.43, self.preview, min(inner-24, 226 if wide else 56 if short else 76),
                      tag=("preview", "drop"))
        title = self.tr("Click to select a folder", "Haz clic para elegir una carpeta")
        if self.dnd_available and self.settings.enable_drag_drop:
            title = self.tr("Drag your folder here", "Arrastra tu carpeta aquí")
        if self.drag:
            title = self.tr("Release to select", "Suelta para seleccionar")
        elif self.folders:
            title = self.tr(f"{len(self.folders)} selected", f"{len(self.folders)} seleccionadas")
            if len(self.folders) == 1:
                title = next(iter(self.folders)).name
                if len(title) > int(inner/9):
                    title = title[:int(inner/9)-1] + "…"
        if not self.folders and not self.drag:
            center = y+62+drop_h/2
            if not short:
                size = 32 if wide else 15
                cy = center-(54 if wide else 27)
                points = [(-1, -.72), (-.27, -.72), (0, -.44), (1, -.44), (1, .72), (-1, .72)]
                b.create_polygon([(b.px(mid+dx*size), b.px(cy+dy*size)) for dx, dy in points],
                                 fill="", outline=t["accent"], width=b.px(2), tags="drop")
            b.label(mid, center+(10 if wide else 4), title, 17 if wide else 14, t["text"], True, "center", "drop")
            if self.dnd_available and self.settings.enable_drag_drop:
                b.label(mid, center+(42 if wide else 26), self.tr("or click to select it", "o haz clic para elegirla"),
                        14, t["accent"], anchor="center", tag="drop")
        else:
            b.label(mid, y+62+drop_h-20, title, 14, t["accent"], True, "center", "drop")
        self.symbol_choices(a, y+drop_h+76, inner)
        line = y+drop_h+191
        b.button("apply", a, line, inner, 44, self.tr("Apply color", "Aplicar color"),
                 lambda: self.run("apply"), primary=True, disabled=not self.folders or self.busy or not self.valid)
        line += 54
        half = (inner-8)/2
        b.button("restore", a, line, half, 38, self.tr("Restore", "Restaurar"), lambda: self.run("restore"),
                 disabled=self.busy or not self.folders)
        b.button("undo", a+half+8, line, half, 38, self.tr("Undo", "Deshacer"), lambda: self.run("undo"),
                 disabled=self.busy or not self.undo)
        if self.busy:
            b.button("cancel", a, line+44, inner, 32, self.tr("Cancel", "Cancelar"), self.cancel)
            if wide:
                b.rect(a, line+80, inner, 6, t["line"], 3)
                progress = (self.batch.total-len(self.batch.pending)) / max(1, self.batch.total)
                indicator = b.create_rectangle(b.px(a), b.px(line+80), b.px(a), b.px(line+86),
                                               fill=t["accent"], width=0)
                start = self.batch.last_progress
                self.batch.last_progress = progress

                def fill(amount):
                    fraction = start + (progress-start)*amount
                    b.coords(indicator, b.px(a), b.px(line+80), b.px(a+inner*fraction), b.px(line+86))

                if progress:
                    self.animate(fill, channel="progress")
        elif not wide and not short:
            b.label(a, line+66, self.tr("Selected", "Elegido")+"   "+self.color, 13, t["muted"])
        right = x+left+CARD_GAP if wide else x
        top = y if wide else y+h+14
        bottom = self.colors(right, top, w-left-CARD_GAP if wide else w)
        if self.folders or self.results:
            bottom = self.selection(bottom+14)
        return self.gallery(bottom+16)

    def colors(self, x, y, w):
        b, t = self.body, self.theme
        cols = 6 if w >= 410 else 5 if w >= 350 else 3
        rows = (len(SWATCHES)+cols-1)//cols
        height = 94
        card_height = 584 + (rows-6)*54
        b.rect(x, y, w, card_height, t["card"], 20, t["line"])
        x += 16
        w -= 32
        b.label(x, y+30, self.tr("Color palette", "Paleta de color"), 18 if w > 320 else 15, bold=True)
        b.button("favorite", x+w-104, y+12, 104, 36, self.tr("Save", "Guardar"), self.favorite,
                 icon="\ue734", disabled=not self.valid, hint=self.tr("Save color", "Guardar color"))
        cell = w/cols
        for i, (en, es, color) in enumerate(SWATCHES):
            center, line = x+cell*(i%cols+.5), y+57+(i//cols)*54
            key = f"color{i}"
            b.button(key, center-16, line+19, 32, 32, "", lambda c=color: self.select(c), fill=color,
                     active=color == self.color, hint=self.tr(en, es)+"  "+color)
            name = self.tr(en, es)
            b.label(center, line+7, name, 11 if len(name) > 8 else 12, t["text"], color == self.color, "center", key)
            if color == self.color:
                b.check(center, line+35, color, key)
        top = y+65+54*rows
        self.picker = (x, top, w, height)
        hue, sat, value = self.hsv
        b.picture(x+w/2, top+height/2, ImageEnhance.Brightness(spectrum()).enhance(value), w, height)
        cx, cy = b.px(x+w*hue), b.px(top+height*(1-sat))
        r = b.px(6)
        b.create_oval(cx-r, cy-r, cx+r, cy+r, outline="white", width=3)
        self.marker = b.create_oval(cx-r-2, cy-r-2, cx+r+2, cy+r+2, outline="#0B1437")
        top += height + 10
        gradient = self.brightness_gradient(hue, sat)
        b.picture(x+w/2, top+9, gradient, w, 18)
        b.rect(x+value*w-4, top-2, 8, 22, "#FFFFFF", 4, "#0B1437")
        self.brightness = top
        top += 36
        widths = [w*.36, w*.21, w*.21, w*.21]
        a = x
        for field, name, size in zip(self.fields, ("HEX", "R", "G", "B"), widths):
            b.label(a+size/2, top, name, 12, t["muted"], anchor="center")
            field.configure(bg=t["inset"], fg=t["text"], insertbackground=t["text"],
                            highlightcolor=t["accent"], highlightbackground=t["line"] if self.valid else t["error"],
                            font=(self.family, -b.px(14)))
            b.create_window(b.px(a+size/2), b.px(top+26), window=field, width=b.px(size-6), height=b.px(32))
            a += size
        return y+card_height

    def symbol_choices(self, x, symbol_y, w):
        b, t = self.body, self.theme
        ink = self.settings.symbol_color
        b.label(x, symbol_y+12, self.tr("Symbols", "Símbolos"), 15, bold=True)
        b.button("save_style", x+w-136, symbol_y-3, 136, 28, self.tr("Save style", "Guardar estilo"),
                 self.save_style, disabled=self.busy or not self.valid, size=13,
                 hint=self.tr("Save color, symbol and sharpness", "Guarda el color, el símbolo y la nitidez"))
        symbol_cols = 5
        cell = w/symbol_cols
        for i, symbol in enumerate(EMOJI):
            key = f"emoji{i}"
            a = x+(i%symbol_cols)*cell
            row = symbol_y+29+(i//symbol_cols)*43
            b.button(key, a+2, row, cell-4, 39, "" if symbol else "×",
                     lambda mark=symbol: self.set_emoji(mark), active=symbol == self.symbol_id,
                     size=21, hint=self.tr(*SYMBOLS[symbol][1:]) if symbol else self.tr("Remove symbol", "Quitar símbolo"))
            if symbol:
                mark = visible_artwork(self.emoji if symbol == self.symbol_id else symbol)
                if ctk.get_appearance_mode() == "Light" and (symbol != self.symbol_id or ink == "#FFFFFF"):
                    dark = Image.new("RGBA", mark.size, "#0B1437")
                    dark.putalpha(mark.getchannel("A"))
                    mark = dark
                ratio = 26/max(mark.size)
                b.picture(a+cell/2, row+19.5, mark, mark.width*ratio, mark.height*ratio, tag=key)

    @staticmethod
    def brightness_gradient(hue, sat):
        gradient = Image.new("RGB", (256, 1))
        gradient.putdata([tuple(round(v*255) for v in colorsys.hsv_to_rgb(hue, sat, i/255)) for i in range(256)])
        return gradient

    def pick(self, event):
        if not self.picker:
            return
        x, y, w, h = self.picker
        px, py = event.x/self.scale, self.body.canvasy(event.y)/self.scale
        if not x <= px <= x+w:
            return
        hue, sat, value = self.theme_hsv if self.page == 5 else self.hsv
        if y <= py <= y+h:
            hue, sat = (px-x)/w, 1-(py-y)/h
        elif self.brightness-4 <= py <= self.brightness+24:
            value = (px-x)/w
        else:
            return
        color = "#%02X%02X%02X" % tuple(round(v*255) for v in colorsys.hsv_to_rgb(hue, sat, value))
        if self.page == 5:
            self.theme_hsv = (hue, sat, value)
            self.set_theme_color(color)
        else:
            self.select(color, (hue, sat, value))

    def scroll_to_field(self, event):
        b = self.body
        offset = b.canvasy(0)
        top = event.widget.winfo_y() + offset
        bottom = top + event.widget.winfo_height()
        if top < offset or bottom > offset + b.winfo_height():
            b.yview_moveto(max(0, top - b.px(60)) / float(b.cget("scrollregion").split()[-1]))

    def edit(self, event):
        if event.keysym in ("Tab", "Return", "Left", "Right", "Shift_L", "Control_L") or event.state & 4:
            return
        try:
            if event.widget == self.fields[0]:
                color = normalize_hex_color(event.widget.get())
            else:
                values = [field.get() for field in self.fields[1:]]
                if not all(v.isascii() and v.isdigit() and len(v) <= 3 and int(v) <= 255 for v in values):
                    raise ValueError
                color = "#%02X%02X%02X" % tuple(map(int, values))
            self.select(color, source=event.widget)
        except ValueError:
            self.valid = False
            self.notify(self.tr("Use six HEX digits or RGB values from 0 to 255.",
                                "Usa seis dígitos HEX o valores RGB de 0 a 255."), "error")
            self.draw()

    def select(self, color, hsv=None, source=None):
        self.valid, self.color = True, color
        rgb = bytes.fromhex(color[1:])
        self.hsv = hsv or colorsys.rgb_to_hsv(*(v/255 for v in rgb))
        for field, value in zip(self.fields, (color, *map(str, rgb))):
            if field != source:
                field.delete(0, "end")
                field.insert(0, value)
        self.notify("")
        self.preview_request()
        if hasattr(self, "theme"):
            self.draw()
            if self.page == 0 and hsv is None:
                item = self.marker
                x1, y1, x2, y2 = self.body.coords(item)

                def ring(amount):
                    pad = self.body.px(5 * (1-amount))
                    self.body.coords(item, x1-pad, y1-pad, x2+pad, y2+pad)

                self.animate(ring, channel="picker")

    def set_emoji(self, emoji):
        self.symbol_id = emoji
        ink = self.settings.symbol_color
        self.emoji = recolor(emoji, ink) if emoji in SYMBOLS and ink != "#FFFFFF" else emoji
        self.preview_request()
        self.draw()

    def preview_request(self):
        if self.render:
            self.render.cancel()
        self.render = self.pool.submit(FolderIconGenerator.preview, self.color, self.emoji, sharp=self.settings.sharp)
        self.after(12, self.preview_ready, self.render)

    def preview_ready(self, future):
        if future != self.render:
            return
        if not future.done():
            self.after(12, self.preview_ready, future)
            return
        try:
            self.preview = future.result()
        except (OSError, ValueError):
            self.notify(self.tr("Preview unavailable", "Vista previa no disponible"), "error")
            return
        if self.page == 0:
            self.draw()
            self.pulse_preview()

    def pulse_preview(self):
        body = self.body
        ids = body.find_withtag("preview")
        if not ids:
            return
        item = ids[0]
        x, y = body.coords(item)
        self.animate(lambda progress: body.coords(item, x, y - body.px(6)*(1-progress)))

    def selection(self, y):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        for i, folder in enumerate(dict.fromkeys([*self.folders, *self.results])):
            b.rect(x, y, w, 64 if self.appearance_option("compact") else 72, t["card"], 12, t["line"])
            name = folder.name
            limit = max(10, int((w-105)/9))
            b.label(x+14, y+22, name if len(name) <= limit else name[:limit-1]+"…", 14, bold=True)
            message, tone = self.results.get(folder, ("", "muted"))
            b.label(x+14, y+47, message, 13, t[tone])
            if folder in self.folders:
                b.button(f"remove{i}", x+w-46, y+18, 34, 36, "×", lambda path=folder: self.remove(path),
                         disabled=self.busy, hint=str(folder))
                b.button(f"tools{i}", x+w-86, y+18, 34, 36, "", lambda path=folder: self.folder_tools(path),
                         icon="\ue712", disabled=self.busy, hint=self.tr("Folder options", "Opciones de carpeta"))
            y += 68 if self.appearance_option("compact") else 80
        return y

    def folder_tools(self, folder):
        menu_widget = tk.Menu(self, tearoff=False)
        menu_widget.add_command(label=self.tr("Restore this folder", "Restaurar esta carpeta"),
                                command=lambda: self.run("restore", {folder: self.folders[folder]}))
        menu_widget.add_command(label=self.tr("Copy path", "Copiar ruta"), command=lambda: self.copy(folder))
        menu_widget.add_command(label=self.tr("Rename…", "Renombrar…"), command=lambda: self.rename(folder))
        menu_widget.tk_popup(self.winfo_pointerx(), self.winfo_pointery())

    def review_batch(self):
        for folder, expected in self.folders.items():
            try:
                if identity(folder.lstat()) != expected:
                    raise OSError("Folder changed.")
                style = F.current_style(folder)
                if style == [self.color, self.emoji]:
                    label = self.tr("Same color and symbol", "Mismo color y símbolo")
                elif style:
                    label = f"{style[0]}  →  {self.color}"
                else:
                    label = self.tr("Ready to apply", "Lista para aplicar")+"  "+self.color
                self.results[folder] = (label, "muted")
            except (OSError, ValueError):
                self.results[folder] = (self.tr("Check this folder", "Revisa esta carpeta"), "error")
        self.draw()
        self.body.yview_moveto(self.body.bbox(self.body.actions["remove0"][1])[1] /
                               float(self.body.cget("scrollregion").split()[-1]))

    def copy(self, path):
        self.clipboard_clear()
        self.clipboard_append(str(path))
        self.notify(self.tr("Path copied", "Ruta copiada"))

    def rename(self, folder):
        name = simpledialog.askstring(self.tr("Rename folder", "Renombrar carpeta"),
                                      self.tr("Links to this path may stop working. New name",
                                              "Los enlaces a esta ruta podrían fallar. Nuevo nombre"),
                                      initialvalue=folder.name, parent=self)
        if not name or name == folder.name:
            return
        try:
            target = F.rename(str(folder), name, self.folders[folder])
            self.folders = {target if item == folder else item: key for item, key in self.folders.items()}
            self.results[target] = self.results.pop(folder, ("", "muted"))
            self.undo.clear()
            self.app_state.renamed(folder, target)
            self.draw()
        except (ValueError, OSError):
            self.notify(self.tr("Invalid name, conflict or access denied.",
                                "Nombre inválido, conflicto o acceso denegado."), "error")

    def remove(self, path):
        self.folders.pop(path)
        self.results.pop(path, None)
        self.draw()

    def browse(self):
        path = filedialog.askdirectory(parent=self, title=self.tr("Select a folder", "Elige una carpeta"),
                                       mustexist=True)
        if path:
            self._set_folder(path)

    def _set_folder(self, path, *, redraw=True):
        try:
            folder = F._validate_folder(path)
            key = identity(folder.lstat())
            style = F.current_style(folder)
            if key not in self.folders.values():
                self.folders[folder] = key
            label = self.tr("Applied", "Aplicado")+"  "+style[0] if style else self.tr("Ready", "Lista")
            self.results[folder] = (label, "muted")
            self.notify(label, "good")
            if redraw:
                self.draw()
            return True
        except (OSError, ValueError):
            self.notify(self.tr("Folder unavailable or protected.", "Carpeta inaccesible o protegida."), "error")
            return False

    def flash_drop(self, tone):
        if self.page != 0:
            return
        shape = self.drop_shape
        tint = self.theme[tone]
        background = self.theme["inset"]
        border = self.theme["line"]

        def fade(amount):
            self.body.itemconfigure(shape, fill=blend(background, tint, .18*(1-amount)),
                                    outline=blend(tint, border, amount))

        self.animate(fade, channel="feedback", duration=.38)

    def drop_hover(self, event):
        if self.page or self.drag or self.busy or not hasattr(self, "drop_shape"):
            return
        x, y, w, h = self.drop_area
        inside = event and x <= event.x/self.scale <= x+w and y <= self.body.canvasy(event.y)/self.scale <= y+h
        self.body.itemconfigure(self.drop_shape, outline=self.theme["accent" if inside else "line"])

    def enter(self, event):
        if self.page != 0 or self.busy or not self.settings.enable_drag_drop:
            return "refuse_drop"
        self.drag = True
        self.draw()
        shape = self.drop_shape
        self.animate(lambda t: self.body.itemconfigure(shape, fill=blend(self.theme["inset"],
                                                                        self.theme["active"], t)),
                     channel="feedback")
        self.pulse_preview()
        return "copy"

    def leave(self, event):
        self.drag = False
        self.draw()
        return "refuse_drop"

    def drop(self, event):
        if self.page != 0 or self.busy or not self.settings.enable_drag_drop:
            return "refuse_drop"
        self.drag = False
        paths = self.tk.splitlist(event.data)
        accepted = sum(self._set_folder(path, redraw=False) for path in paths)
        if accepted != len(paths):
            self.notify(self.tr(f"{accepted} accepted · {len(paths)-accepted} rejected",
                                f"{accepted} aceptadas · {len(paths)-accepted} rechazadas"), "error")
        self.draw()
        self.flash_drop("good" if accepted == len(paths) and accepted else "error")
        if accepted:
            self.pulse_preview()
        return "copy" if accepted else "refuse_drop"
