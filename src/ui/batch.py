"""Run one folder operation at a time, publishing results on the Tk thread."""

from src.core.folder_manager import FolderManager


class BatchController:
    def __init__(self, view):
        self.view = view
        self.busy = self.cancelled = False
        self.undo = []
        self.results = {}
        self.last_progress = 0

    def start(self, action, folders, style):
        self.busy, self.cancelled = True, False
        self.operation = action
        self.style = style
        self.folders = folders.copy()
        self.pending = list(reversed(self.undo)) if action == "undo" else list(folders)
        self.undo.clear()
        self.total = len(self.pending)
        self.last_progress = 0
        self.results.clear()
        for item in self.pending:
            self.results[self.path(item)] = (self.view.tr("Pending", "Pendiente"), "muted")
        self.view.draw()
        self.advance()

    def path(self, item):
        return item.folder if self.operation == "undo" else item

    def advance(self):
        if self.cancelled or not self.pending:
            self.finish()
            return
        item = self.pending.pop(0)
        path = self.path(item)
        self.results[path] = (self.view.tr("Working…", "En proceso…"), "muted")
        self.view.notify(f"{self.total-len(self.pending)} / {self.total}   {path.name}")
        future = self.view.pool.submit(self.execute, item)
        self.view.after(16, self.complete, future, path)

    def execute(self, item):
        if self.operation == "undo":
            return FolderManager.undo(item)
        expected = self.folders[item]
        if self.operation == "restore":
            return FolderManager.restore_folder(str(item), expected=expected)
        color, mark, sharp = self.style
        return FolderManager.apply_color(str(item), color, emoji=mark, sharp=sharp, expected=expected)

    def complete(self, future, path):
        if not future.done():
            self.view.after(16, self.complete, future, path)
            return
        try:
            result = future.result()
            if not result.success:
                raise OSError(result.error)
            if result.undo:
                self.undo.append(result.undo)
            style = FolderManager.current_style(path)
            color = style[0] if style else self.style[0]
            label = self.view.tr("Applied", "Aplicado")+"  "+color if style else self.view.tr("Restored", "Restaurada")
            if not result.undo and self.operation == "restore" and not style:
                self.results[path] = (self.view.tr("Skipped · No changes", "Omitida · Sin cambios"), "muted")
            else:
                self.results[path] = (label, "good")
            if result.undo or self.operation == "undo":
                self.record(path, color, style)
        except (OSError, ValueError):
            self.results[path] = (self.view.tr("Conflict or access denied", "Conflicto o acceso denegado"), "error")
        self.view.draw()
        self.advance()

    def record(self, path, color, style):
        state = self.view.app_state
        try:
            if self.operation == "apply" and self.style[1] in state.images:
                state.images[self.style[1]] += 1
            state.record_color_application(path, color, "generated_color" if style else "restored")
        except OSError:
            self.results[path] = (self.view.tr("Saved · History error", "Guardado · Error de historial"), "error")

    def finish(self):
        if self.cancelled and self.operation == "undo":
            self.undo = list(reversed(self.pending))
        self.busy = False
        for item in self.pending:
            self.results[self.path(item)] = (self.view.tr("Skipped · Cancelled", "Omitida · Cancelada"), "muted")
        failed = sum(tone == "error" for _, tone in self.results.values())
        success = sum(tone == "good" for _, tone in self.results.values())
        skipped = self.total-success-failed
        self.view.draw()
        if success and not failed and not skipped:
            self.view.pulse_preview()
            self.view.flash_drop("good")
        elif failed:
            self.view.flash_drop("error")
        self.view.notify(self.view.tr(f"{success} completed · {failed} failed · {skipped} skipped",
                                      f"{success} completadas · {failed} fallidas · {skipped} omitidas"),
                         "error" if failed else "muted" if skipped else "good")
