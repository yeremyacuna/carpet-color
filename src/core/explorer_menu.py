from __future__ import annotations

import ctypes
import sys
import winreg
from pathlib import Path

from src.core.palette import MENU_COLORS, PRESETS


MENU_KEY = r"Software\Classes\Directory\shell\CarpetColor"
OWNER = "Carpet Color Explorer integration"
MARKER = "CarpetColorOwner"


def _get(key, name, fallback=None):
    try:
        return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return fallback


def _notify():
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def _owned(path):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
        return _get(key, MARKER) == OWNER


def enabled(path=MENU_KEY):
    try:
        return _owned(path)
    except FileNotFoundError:
        return False


def _delete(path):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
        children = [winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])]
    for name in children:
        _delete(path + "\\" + name)
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)


def _values(key, **values):
    for name, value in values.items():
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)


# RegCreateKeyEx reports whether this invocation created the key or opened an
# existing key. Refuse collisions even if another program creates one concurrently.
def _reserve(path):
    from ctypes import wintypes

    api = ctypes.WinDLL("advapi32", use_last_error=True).RegCreateKeyExW
    api.argtypes = (wintypes.HKEY, wintypes.LPCWSTR, wintypes.DWORD, wintypes.LPWSTR,
                    wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                    ctypes.POINTER(wintypes.HKEY), ctypes.POINTER(wintypes.DWORD))
    api.restype = wintypes.LONG
    key, disposition = wintypes.HKEY(), wintypes.DWORD()
    user = ctypes.c_void_p(ctypes.c_int32(int(winreg.HKEY_CURRENT_USER)).value)
    result = api(user, path, 0, None, 0, winreg.KEY_WRITE, None, ctypes.byref(key), ctypes.byref(disposition))
    if result:
        raise ctypes.WinError(result)
    if disposition.value != 1:
        winreg.CloseKey(key.value)
        raise OSError("The Explorer command name belongs to another application.")
    return key.value


def set_enabled(value, language="en", *, path=MENU_KEY, executable=None, notify=True):
    if not value:
        try:
            if not _owned(path):
                raise OSError("The Explorer command name belongs to another application.")
            _delete(path)
        except FileNotFoundError:
            pass
        if notify:
            _notify()
        return
    if executable is None and not getattr(sys, "frozen", False):
        raise OSError("The Explorer menu requires the portable executable.")
    binary = Path(executable or sys.executable).resolve(strict=True)
    spanish = language == "es"
    if enabled(path):
        set_enabled(False, path=path, notify=False)
    key = _reserve(path)
    try:
        try:
            _values(key, **{MARKER: OWNER, "MUIVerb": "Cambiar color" if spanish else "Change Color",
                           "Icon": f"{binary},0", "SubCommands": "", "MultiSelectModel": "Single"})
        finally:
            winreg.CloseKey(key)
        items = [(name_es if spanish else name, f'--apply-color "{color}"')
                 for name, name_es, color in PRESETS if name in MENU_COLORS]
        items.extend([
            ("Todos los colores…" if spanish else "All colors…", "--folder"),
            ("Restaurar carpeta" if spanish else "Restore Folder", "--restore-folder"),
        ])
        for index, (label, action) in enumerate(items):
            entry = path + rf"\shell\{index:02d}"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, entry) as command:
                _values(command, MUIVerb=label, MultiSelectModel="Single")
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, entry + r"\command") as command:
                _values(command, **{"": f'"{binary}" {action} "%1"'})
    except OSError:
        if enabled(path):
            _delete(path)
        raise
    if notify:
        _notify()
