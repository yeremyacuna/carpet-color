"""Nonblocking About-page release checks and safe diagnostics."""

import json
import os
import platform
import subprocess
import sys
import threading
from pathlib import Path
from datetime import datetime, timezone
from tkinter import messagebox

from src import __version__
from src.core import integration, menu, updates


class UpdatePanel:
    def init_updates(self):
        self.release = self.update_task = self.installer = None
        self.update_error = ""
        self.verifying = False
        self.cancel_download = threading.Event()
        self.periodic_job = None
        self.installed = getattr(sys, "frozen", False) and Path(sys.executable).with_name("unins000.exe").is_file()
        receipt = "review-update-result.json" if self.review else "update-result.json"
        self.update_receipt = self.app_state.state_path.with_name(receipt)
        self.checked = self.settings.last_update_check
        self.update_result = ""
        try:
            expected = json.loads(self.update_receipt.read_text(encoding="utf-8"))["target"]
            self.update_result = self.tr("Update confirmed", "Actualización confirmada") if (
                updates.version(__version__) >= updates.version(expected)) else self.tr(
                    "Update not confirmed", "Actualización sin confirmar")
        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.schedule_update(initial=True)

    def schedule_update(self, initial=False):
        if self.periodic_job:
            self.after_cancel(self.periodic_job)
            self.periodic_job = None
        if self.settings.check_updates:
            self.periodic_job = self.after(1000 if initial else 21600000, self.periodic_update)

    def periodic_update(self):
        self.periodic_job = None
        if self.settings.check_updates and not self.update_task:
            self.check_release()
        self.schedule_update()

    def diagnostic(self):
        data = dict(app="Carpet Color", version=__version__, system=platform.system(),
                    build=platform.version(), architecture=platform.machine(), menu=menu.enabled(),
                    startup=integration.startup_enabled(), last_check=self.checked, error=self.update_error)
        self.clipboard_clear()
        self.clipboard_append(json.dumps(data, indent=2))
        self.notify(self.tr("Diagnostic copied", "Diagnóstico copiado"), "good")

    def check_release(self):
        if self.update_task:
            return
        self.installer = self.release = None
        self.update_error = ""
        self.update_task = self.pool.submit(updates.check)
        self.after(60, self.finish_update)
        self.draw()

    def download_release(self):
        if self.update_task or not self.release or not self.release.url:
            return
        self.cancel_download.clear()
        self.update_task = self.pool.submit(updates.download, self.release, self.cancel_download)
        self.after(60, self.finish_update)
        self.draw()

    def finish_update(self):
        if not self.update_task.done():
            self.after(60, self.finish_update)
            return
        try:
            result = self.update_task.result()
            if isinstance(result, updates.Release):
                self.release = result
            else:
                self.installer = result
        except InterruptedError:
            self.update_error = "cancelled"
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
            self.update_error = "failed"
        self.checked = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        self.settings.last_update_check = self.checked
        self.save()
        self.update_task = None
        if self.page == 4:
            self.draw()

    def open_installer(self):
        if self.update_task or not self.installer or not self.release or not self.installed:
            return
        self.verifying = True
        self.update_task = self.pool.submit(updates.verify_installer, self.installer, self.release)
        self.after(60, self.finish_verification)
        self.draw()

    def finish_verification(self):
        if not self.update_task.done():
            self.after(60, self.finish_verification)
            return
        task, self.update_task = self.update_task, None
        self.verifying = False
        self.draw()
        try:
            status = task.result()
            signature = self.tr("Signature valid", "Firma válida") if status == "Valid" else self.tr(
                "Unsigned installer", "Instalador sin firma")
            prompt = self.tr("Open the installer? Windows will ask you to confirm.",
                             "¿Abrir el instalador? Windows solicitará confirmación.")
            if messagebox.askyesno("Carpet Color", f"{self.release.tag} · SHA-256 ✓\n{signature}\n{prompt}",
                                   parent=self):
                if updates.hash_file(self.installer) != self.release.digest:
                    raise ValueError("Installer changed after confirmation.")
                self.update_receipt.parent.mkdir(parents=True, exist_ok=True)
                self.update_receipt.write_text(json.dumps({"target": self.release.tag}), encoding="utf-8")
                subprocess.Popen([str(self.installer), "/CCUpdate=1", f"/DIR={Path(sys.executable).parent}"],
                                 cwd=self.installer.parent)
                self.close()
        except (OSError, ValueError, subprocess.SubprocessError):
            self.notify(self.tr("Installer verification failed", "Falló la verificación del instalador"), "error")

    def update_panel(self, y):
        b, t = self.body, self.theme
        x, w = self.left+22, self.content-44
        b.label(x, y+19, self.tr("Updates", "Actualizaciones"), 19, bold=True)
        y += 44
        intro = b.label(x, y, self.tr("Check GitHub for stable Windows releases. Downloads and installation require your approval.",
                                     "Consulta las versiones estables de Windows en GitHub. Tú decides cuándo descargar e instalar."),
                        14, t["muted"], anchor="nw", width=w)
        y = b.bbox(intro)[3]/self.scale+16
        if self.verifying:
            status = self.tr("Verifying installer…", "Verificando instalador…")
        elif self.update_task:
            status = self.tr("Checking GitHub…", "Consultando GitHub…") if not self.release else self.tr(
                "Downloading…", "Descargando…")
        elif self.update_error:
            status = self.tr("Cancelled", "Cancelada") if self.update_error == "cancelled" else self.tr(
                "Check failed. Try again.", "Falló la comprobación. Reintenta.")
        elif self.installer:
            status = self.tr("Downloaded · SHA-256 verified", "Descargado · SHA-256 verificado")
        elif self.release:
            status = self.tr("New stable release", "Nueva versión estable") if self.release.newer else self.tr(
                "No newer stable release", "Sin versión estable más reciente")
        else:
            status = self.tr("Check the official GitHub release", "Consultar la versión oficial en GitHub")
        if self.release:
            status += f" · {self.release.tag} · {self.release.date}"
        if self.checked:
            status += "\n" + self.checked
        if self.update_result:
            status += "\n" + self.update_result
        label = b.label(x, y, status, 16, t["text"], anchor="nw", width=w)
        y = b.bbox(label)[3]/self.scale+14
        if self.release and self.release.notes:
            note = b.label(x, y, self.release.notes, 13, t["muted"], anchor="nw", width=w)
            y = b.bbox(note)[3]/self.scale+12
        b.button("check", x, y, (w-8)/2, 38, self.tr("Check GitHub", "Consultar GitHub"), self.check_release,
                 disabled=bool(self.update_task))
        if self.verifying:
            pass
        elif self.update_task and self.release:
            b.button("cancel_download", x+(w+8)/2, y, (w-8)/2, 38, self.tr("Cancel", "Cancelar"),
                     self.cancel_download.set)
        elif self.installer:
            b.button("open_setup", x+(w+8)/2, y, (w-8)/2, 38, self.tr("Open installer", "Abrir instalador"),
                     self.open_installer)
        elif self.release and self.release.newer and self.installed:
            b.button("download", x+(w+8)/2, y, (w-8)/2, 38, self.tr("Download", "Descargar"),
                     self.download_release, disabled=not self.release.url)
        elif self.release and self.release.newer:
            b.button("portable_update", x+(w+8)/2, y, (w-8)/2, 38, self.tr("Release", "Versión"),
                     lambda: os.startfile(f"https://github.com/{updates.PROJECT}/releases/tag/{self.release.tag}"))
        y += 50
        b.label(x, y+15, self.tr("At launch and every 6 hours", "Al iniciar y cada 6 horas"),
                15, width=w-70)
        b.switch("check_updates", x+w-54, y, self.settings.check_updates,
                 lambda: self.preference("check_updates", not self.settings.check_updates),
                 self.tr("Check only", "Solo comprobar"))
        return y+38
