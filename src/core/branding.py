"""Color Fold presentation variants and explicit, per-shortcut icon updates."""

import os
import ctypes
from ctypes import wintypes
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from src.core.icon_generator import resource_path


VARIANTS = ("original", "light", "dark", "outline")


class WindowIcons:
    """Keep the title and taskbar HICONs alive until the window is destroyed."""

    def __init__(self):
        self.user = ctypes.WinDLL("user32", use_last_error=True)
        self.user.GetParent.argtypes = (wintypes.HWND,)
        self.user.GetParent.restype = wintypes.HWND
        self.user.GetDpiForWindow.argtypes = (wintypes.HWND,)
        self.user.GetDpiForWindow.restype = wintypes.UINT
        self.user.LoadImageW.argtypes = (wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                         ctypes.c_int, ctypes.c_int, wintypes.UINT)
        self.user.LoadImageW.restype = wintypes.HANDLE
        self.user.SendMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        self.user.SendMessageW.restype = wintypes.LPARAM
        self.user.DestroyIcon.argtypes = (wintypes.HICON,)
        self.handles = []
        self.current = None

    def apply(self, window, path):
        hwnd = self.user.GetParent(window.winfo_id())
        if not hwnd:
            return
        dpi = self.user.GetDpiForWindow(hwnd) or 96
        if self.current == (hwnd, dpi, path):
            return
        handles = []
        for pixels in (16, 24):
            edge = round(pixels * dpi / 96)
            handle = self.user.LoadImageW(None, str(path), 1, edge, edge, 0x10)
            if not handle:
                for loaded in handles:
                    self.user.DestroyIcon(loaded)
                return
            handles.append(handle)
        for kind, handle in enumerate(handles):
            self.user.SendMessageW(hwnd, 0x80, kind, handle)  # WM_SETICON
        self.release()
        self.handles = handles
        self.current = (hwnd, dpi, path)

    def release(self):
        for handle in self.handles:
            self.user.DestroyIcon(handle)
        self.handles.clear()
        self.current = None


@lru_cache(maxsize=4)
def logo(variant):
    if variant not in VARIANTS:
        raise ValueError("Unknown logo variant.")
    with Image.open(resource_path(f"assets/icons/fold/{variant}.png")) as source:
        image = source.convert("RGBA")
    image = image.crop(image.getbbox())
    image.thumbnail((512, 512), Image.Resampling.LANCZOS)
    return image


def icon_file(directory, variant):
    if variant not in VARIANTS:
        raise ValueError("Unknown logo variant.")
    icon = directory / f"color-fold-v2-{variant}.ico"
    directory.mkdir(parents=True, exist_ok=True)
    data = resource_path(f"assets/icons/fold/{variant}.ico").read_bytes()
    if icon.is_file() and icon.read_bytes() == data:
        return icon
    with tempfile.NamedTemporaryFile(dir=directory, suffix=".ico", delete=False) as temp:
        file = Path(temp.name)
    try:
        file.write_bytes(data)
        file.replace(icon)
    finally:
        file.unlink(missing_ok=True)
    return icon


def change_shortcut(icon, review):
    if review:
        target = Path(os.environ["LOCALAPPDATA"]) / "Programs/Carpet Color V2/Carpet Color.exe"
        link = "Carpet Color V2.lnk"
    elif getattr(sys, "frozen", False):
        target = Path(sys.executable)
        link = "Carpet Color.lnk"
    else:
        raise ValueError("No installed shortcut for this profile.")
    if not target.is_file():
        raise FileNotFoundError(target)
    update_link(icon, target, link, review)


def update_link(icon, target, link, review):
    """Check the stored target and preserve arguments and working directory."""
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    command = """
$ErrorActionPreference = 'Stop'
$path = Join-Path ([Environment]::GetFolderPath('Programs')) $env:CC_LINK
if (!(Test-Path -LiteralPath $path -PathType Leaf)) { exit 1 }
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
if ($shortcut.TargetPath -ne $env:CC_TARGET) { exit 1 }
if ($env:CC_REVIEW -eq '1' -and $shortcut.Arguments -ne '--review') { exit 1 }
$shortcut.IconLocation = $env:CC_ICON + ',0'
$shortcut.Save()
"""
    env = dict(os.environ, CC_TARGET=str(target), CC_ICON=str(icon), CC_LINK=link,
               CC_REVIEW="1" if review else "0", PSModulePath=str(shell.parent / "Modules"))
    subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-Command", command],
                   env=env, capture_output=True, check=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
