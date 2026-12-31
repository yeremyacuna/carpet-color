"""Native folder customization and targeted Explorer notifications."""

import ctypes
from ctypes import wintypes as w
from pathlib import Path


class FolderSettings(ctypes.Structure):
    _fields_ = [
        ("size", w.DWORD), ("mask", w.DWORD), ("view", w.LPVOID),
        ("template", w.LPWSTR), ("template_length", w.DWORD), ("version", w.LPWSTR),
        ("tip", w.LPWSTR), ("tip_length", w.DWORD), ("clsid", w.LPVOID),
        ("flags", w.DWORD), ("icon", w.LPWSTR), ("icon_length", w.DWORD),
        ("index", ctypes.c_int), ("logo", w.LPWSTR), ("logo_length", w.DWORD),
    ]


def confirm_icon(folder: Path, icon: Path):
    """Have the Shell process the same relative IconResource already staged in desktop.ini."""
    # SHGetSetFolderCustomSettings accepts at most MAX_PATH including the terminator.
    if len(str(folder).encode("utf-16-le")) >= 520:
        return
    try:
        update = ctypes.windll.shell32.SHGetSetFolderCustomSettings
    except AttributeError:
        return
    update.argtypes = (ctypes.POINTER(FolderSettings), w.LPCWSTR, w.DWORD)
    update.restype = w.LONG
    settings = FolderSettings()
    settings.size = ctypes.sizeof(settings)
    settings.mask = 0x10  # FCSM_ICONFILE
    settings.icon = f".\\{icon.relative_to(folder)}"
    notify(folder)
    result = update(ctypes.byref(settings), str(folder), 2)  # FCS_FORCEWRITE
    if result:
        raise OSError(f"Windows rejected the folder icon (HRESULT 0x{result & 0xffffffff:08X}).")


def notify(folder: Path):
    change = ctypes.windll.shell32.SHChangeNotify
    change.argtypes = (w.LONG, w.UINT, w.LPCWSTR, w.LPCWSTR)
    change.restype = None
    # Deliver item events before the Shell reads the new resource.
    # These calls run on the folder worker, away from Tk.
    queued = 0x2005  # SHCNF_PATHW | SHCNF_FLUSHNOWAIT
    change(0x00000800, queued, str(folder), None)  # SHCNE_ATTRIBUTES
    change(0x00002000, 0x1005, str(folder), None)  # SHCNE_UPDATEITEM
    change(0x00001000, queued, str(folder.parent), None)  # SHCNE_UPDATEDIR
