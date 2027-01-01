"""Explicit per-user startup and uninstall actions for the installed application."""

import sys
import winreg

from src.core import menu


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE = "CarpetColor"


def startup_command():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, VALUE)
    except FileNotFoundError:
        return None


def launch_command():
    suffix = " --review" if sys.argv[1:] == ["--review"] else ""
    return f'"{sys.executable}"{suffix}'


def startup_enabled():
    return startup_command() == (launch_command(), winreg.REG_SZ)


def set_startup(enabled):
    if not getattr(sys, "frozen", False):
        raise ValueError("Startup requires the packaged application.")
    existing = startup_command()
    if existing is not None and not startup_enabled():
        raise FileExistsError("Another program owns the startup entry.")
    if enabled:
        command = launch_command()
        if len(command) > 260:
            raise ValueError("Startup command exceeds the Windows limit.")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, command)
    elif existing is not None:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, VALUE)


def remove_owned_integrations():
    if startup_enabled():
        set_startup(False)
    if menu.owned_by_current_executable():
        menu.configure(False, "en")
