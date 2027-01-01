import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    from src.core.app_state import AppState
    state_path = None

    if sys.argv[1:] == ["--uninstall-integrations"]:
        from src.core.integration import remove_owned_integrations
        remove_owned_integrations()
        return 0

    if sys.argv[1:] == ["--review"]:
        state_path = AppState.default_state_path().with_name("review-state.json")
        if not state_path.exists():
            state = AppState(state_path)
            state.settings.language = "es"
            state.settings.appearance_mode = "system"
            state.settings.remember_history = False
            state.save()
    elif len(sys.argv) == 3 and sys.argv[1] == "--setup" and sys.argv[2] in ("en", "es"):
        state = AppState()
        if not state.state_path.exists():
            state.settings.language = sys.argv[2]
            state.settings.appearance_mode = "system"
            state.settings.remember_history = False
            state.save()
    elif len(sys.argv) > 1:
        from src.core.folder_manager import FolderManager
        from src.core.palette import PALETTE

        if len(sys.argv) != 4 or sys.argv[1] != "--color" or sys.argv[2] not in {c[2] for c in PALETTE}:
            return 2
        state = AppState()
        result = FolderManager.apply_color(sys.argv[3], sys.argv[2])
        if result.success:
            state.record_color_application(result.folder_path, sys.argv[2])
            return 0
        import ctypes
        message = "No se pudo cambiar el color. Revisa la carpeta y los permisos." if (
            state.settings.language == "es") else "Could not change the color. Check the folder and permissions."
        ctypes.windll.user32.MessageBoxW(None, message, "Carpet Color", 16)
        return 1

    from src.ui.main_window import MainWindow

    MainWindow(state_path).mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
