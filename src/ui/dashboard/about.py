import os
from PIL import Image

from src import __version__
from src.core.icon_generator import resource_path

class About:
    def about(self):
        b, t = self.body, self.theme
        x, w = self.left, self.content
        b.rect(x, 74, w, 126, t["card"], 18, t["line"])
        center = x+w/2
        b.picture(center-94, 137, self.brand, 62, 62*self.brand.height/self.brand.width)
        b.label(center-48, 106, "Carpet Color", 22, bold=True)
        b.label(center-48, 138, f"v{__version__}  ·  GPL-3.0", 16, t["accent"])
        b.label(center-48, 168, "Yeremy Acuña Chavez", 15 if w > 300 else 12, t["muted"])
        y = 214
        b.button("support", x, y, w, 48, self.tr("Support Carpet Color on Ko-fi", "Apoya Carpet Color en Ko-fi"),
                 lambda: os.startfile("https://ko-fi.com/yeremyacu"), hint="ko-fi.com/yeremyacu")
        with Image.open(resource_path("assets/symbols/kofi.png")) as image:
            b.picture(x+24, y+24, image, 23, tag="support")
        y += 62
        start = y
        y = self.update_panel(y+12)
        card = b.rect(x, start, w, y-start+12, t["card"], 8, t["line"])
        b.tag_lower(card)
        y += 26
        sections = (
            (self.tr("Permissions", "Permisos"),
             self.tr("Runs with your account. Applying a color needs write access to the selected folder. "
                     "The app writes desktop.ini and a hidden icon. Restore uses the local recovery record.",
                     "Para cambiar el color, necesitas permiso para escribir en la carpeta elegida. "
                     "Carpet Color guarda el icono y configura desktop.ini para que Explorer lo muestre. "
                     "Restaurar recupera la configuración anterior. Puedes activar el menú de Explorer "
                     "y el inicio con Windows por separado en Ajustes.")),
            (self.tr("Privacy", "Privacidad"),
             self.tr("Settings, favorites and recovery records stay in LocalAppData. Clear Recents to remove "
                     "saved paths and colors. GitHub receives your IP and app version when checking for updates.",
                     "Tus ajustes, favoritos y miniaturas se guardan en este equipo. Puedes desactivar "
                     "el historial en Ajustes y borrar las rutas recientes desde Recientes. "
                     "Cuando compruebas si hay una actualización, GitHub recibe tu dirección IP y la versión de la app.")),
            (self.tr("Credits", "Créditos"),
             self.tr("Design and development by Yeremy Acuña Chavez. Folder artwork from your Windows installation. "
                     "Python, CustomTkinter, Pillow, tkinterdnd2, PyInstaller and Inno Setup.",
                     "Diseño y desarrollo de Yeremy Acuña Chavez. Iconos de tu instalación de Windows. "
                     "Python, CustomTkinter, Pillow, tkinterdnd2, PyInstaller e Inno Setup.")),
        )
        for title, description in sections:
            text = b.label(x+22, y+58, description, 16, t["text"], anchor="nw", width=w-44)
            height = (b.bbox(text)[3]-b.bbox(text)[1])/self.scale + 82
            card = b.rect(x, y, w, height, t["card"], 14, t["line"])
            b.tag_lower(card, text)
            b.label(x+22, y+30, title, 19, bold=True)
            y += height+12
        b.button("source", x, y, (w-10)/2, 38, self.tr("Repository", "Repositorio"),
                 lambda: os.startfile("https://github.com/yeremyacuna/carpet-color"))
        b.button("author", x+(w+10)/2, y, (w-10)/2, 38, self.tr("Author", "Autor"),
                 lambda: os.startfile("https://github.com/yeremyacuna"))
        y += 48
        b.button("license", x, y, (w-10)/2, 38, "GPL-3.0",
                 lambda: os.startfile(str(resource_path("LICENSE"))))
        b.button("diagnostic", x+(w+10)/2, y, (w-10)/2, 38,
                 self.tr("Copy diagnostic", "Copiar diagnóstico"), self.diagnostic, size=12)
        notices = resource_path("THIRD_PARTY.txt")
        if notices.is_file():
            y += 48
            b.button("notices", x, y, w, 38, self.tr("Third-party licenses", "Licencias de terceros"),
                     lambda: os.startfile(str(notices)))
        return y+54
