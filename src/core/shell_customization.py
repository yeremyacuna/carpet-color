from __future__ import annotations

import ctypes
from ctypes import wintypes


class _FolderCustomSettings(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD), ("mask", wintypes.DWORD), ("view_id", ctypes.c_void_p),
        ("template", wintypes.LPWSTR), ("template_chars", wintypes.DWORD),
        ("template_version", wintypes.LPWSTR), ("info_tip", wintypes.LPWSTR),
        ("info_tip_chars", wintypes.DWORD), ("class_id", ctypes.c_void_p), ("flags", wintypes.DWORD),
        ("icon_file", wintypes.LPWSTR), ("icon_chars", wintypes.DWORD), ("icon_index", ctypes.c_int),
        ("logo", wintypes.LPWSTR), ("logo_chars", wintypes.DWORD),
    ]


def refresh_owned_icon(folder, resource: str) -> None:
    """Ask the Shell to reread an relative icon resource already installed by the app."""
    path = str(folder)
    if len(path.encode("utf-16-le")) // 2 >= 260:
        return  # This API only supports MAX_PATH, even if file operations support longer paths.

    settings = _FolderCustomSettings()
    settings.size = ctypes.sizeof(settings)
    settings.mask = 0x10  # FCSM_ICONFILE
    settings.icon_file = resource
    settings.icon_chars = len(resource) + 1
    update = ctypes.windll.shell32.SHGetSetFolderCustomSettings
    update.argtypes = (ctypes.POINTER(_FolderCustomSettings), wintypes.LPCWSTR, wintypes.DWORD)
    update.restype = wintypes.LONG
    update(ctypes.byref(settings), path, 2)  # FCS_FORCEWRITE
