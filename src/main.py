from __future__ import annotations

import argparse
import ctypes
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.core.app_state import AppState
from src.core.folder_manager import FolderManager


def main():
    parser = argparse.ArgumentParser(prog="Carpet Color")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--folder", metavar="FOLDER")
    actions.add_argument("--apply-color", nargs=2, metavar=("HEX", "FOLDER"))
    actions.add_argument("--restore-folder", metavar="FOLDER")
    arguments = parser.parse_args()
    if arguments.apply_color or arguments.restore_folder:
        if arguments.apply_color:
            color, folder = arguments.apply_color
            result = FolderManager.apply_color(folder, color)
        else:
            result = FolderManager.restore_folder(arguments.restore_folder)
        if result.success and result.changed and result.revision and result.folder_path:
            state = AppState()
            state.last_batch = [{"path": str(result.folder_path), "id": state.folder_id(result.folder_path),
                                 "action": "apply" if arguments.apply_color else "restore",
                                 "revision": result.revision}]
            if arguments.apply_color:
                state.record_color_application(result.folder_path, arguments.apply_color[0], save=False)
            state.save()
        if not result.success:
            from src.ui.strings import error_text, translate

            language = AppState().settings.language
            message = error_text(language, result.error or result.message)
            ctypes.windll.user32.MessageBoxW(None, message, translate(language, "Carpet Color"), 0x10)
        return 0 if result.success else 1
    from src.ui.main_window import MainWindow

    app = MainWindow()
    if arguments.folder:
        app.select_folders([arguments.folder])
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
