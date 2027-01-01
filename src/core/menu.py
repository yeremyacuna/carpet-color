"""Opt-in, per-user cascading verb for the classic Directory menu."""

import sys
import winreg
from pathlib import Path

from src.core.palette import MENU_COLORS, PALETTE


KEY = r"Software\Classes\Directory\shell\CarpetColor"
OWNER = "Carpet Color / Color Fold"


def _read(path):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
        children, values, _ = winreg.QueryInfoKey(key)
        return ({winreg.EnumValue(key, i)[0]: winreg.EnumValue(key, i)[1:] for i in range(values)},
                [winreg.EnumKey(key, i) for i in range(children)])


def enabled():
    try:
        return _read(KEY)[0].get("Owner") == (OWNER, winreg.REG_SZ)
    except FileNotFoundError:
        return False


def owned_by_current_executable():
    if not enabled():
        return False
    fields, _ = _read(KEY)
    return Path(fields.get("Icon", ("",))[0]) == Path(sys.executable)


def _values(language, exe=None):
    if exe is None and not getattr(sys, "frozen", False):
        raise OSError("The context menu requires the portable executable.")
    exe = Path(exe or sys.executable)
    if "%" in str(exe):
        raise ValueError("The executable path contains a percent sign.")
    spanish = language == "es"
    entries = {"": {"Owner": OWNER, "MUIVerb": "Cambiar color" if spanish else "Change Color",
                    "Icon": str(exe), "SubCommands": "", "MultiSelectModel": "Single"},
               "shell": {}}
    for index in MENU_COLORS:
        item = PALETTE[index]
        path = f"shell\\{index:02}"
        entries[path] = {"MUIVerb": item[spanish]}
        entries[path + "\\command"] = {"": f'"{exe}" --color {item[2]} "%1"'}
    return entries


def configure(active, language):
    if enabled():
        if not owned_by_current_executable():
            raise FileExistsError("Another copy owns the Explorer menu.")
        values, children = _read(KEY)
        if set(values) != {"Owner", "MUIVerb", "Icon", "SubCommands", "MultiSelectModel"} or children != ["shell"]:
            raise OSError("The context menu contains external entries.")
        expected = _values("es" if values["MUIVerb"][0] == "Cambiar color" else "en", values["Icon"][0])
        for suffix, fields in expected.items():
            path = KEY + ("\\" + suffix if suffix else "")
            actual, keys = _read(path)
            expected_keys = [part.rsplit("\\", 1)[-1] for part in expected
                             if part and part.rpartition("\\")[0] == suffix]
            if (actual != {k: (v, winreg.REG_SZ) for k, v in fields.items()}
                    or sorted(keys) != sorted(expected_keys)):
                raise OSError("The context menu was changed externally.")
        for suffix in reversed(expected):
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, KEY + ("\\" + suffix if suffix else ""))
    if not active:
        return
    entries = _values(language)
    try:
        _read(KEY)
    except FileNotFoundError:
        pass
    else:
        raise FileExistsError("A third-party context menu already exists.")
    created = []
    try:
        for suffix, fields in entries.items():
            path = KEY + ("\\" + suffix if suffix else "")
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
                created.append(path)
                for field, value in fields.items():
                    winreg.SetValueEx(key, field, 0, winreg.REG_SZ, value)
    except OSError:
        for path in reversed(created):
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
        raise
