"""Keep the resizable Windows frame and replace the caption with the dashboard toolbar."""

import ctypes
from ctypes import wintypes


class WindowFrame:
    def __init__(self, window):
        self.window = window
        self.user = ctypes.WinDLL("user32", use_last_error=True)
        self.user.GetParent.argtypes = (wintypes.HWND,)
        self.user.GetParent.restype = wintypes.HWND
        self.user.GetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int)
        self.user.SetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int, ctypes.c_long)
        self.user.SetWindowPos.argtypes = (wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                           ctypes.c_int, ctypes.c_int, wintypes.UINT)
        self.user.SendMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        self.user.SendMessageW.restype = wintypes.LPARAM
        window.topbar.bind("<ButtonPress-1>", self.move, add="+")
        window.topbar.bind("<Double-Button-1>", self.maximize)
        window.topbar.bind("<Button-3>", self.menu)

    def handle(self):
        return self.user.GetParent(self.window.winfo_id())

    def apply(self):
        if self.window.attributes("-fullscreen"):
            return
        handle = self.handle()
        if not handle:
            return
        style = self.user.GetWindowLongW(handle, -16)
        if style & 0x00C00000:
            self.user.SetWindowLongW(handle, -16, style & ~0x00C00000)
            self.user.SetWindowPos(handle, None, 0, 0, 0, 0, 0x37)

    def move(self, event):
        if self.window.topbar.at(event) or self.window.attributes("-fullscreen"):
            return
        self.user.ReleaseCapture()
        self.user.SendMessageW(self.handle(), 0xA1, 2, 0)

    def maximize(self, event):
        if not self.window.topbar.at(event) and not self.window.attributes("-fullscreen"):
            self.window.state("normal" if self.window.state() == "zoomed" else "zoomed")

    def menu(self, event):
        self.user.SendMessageW(self.handle(), 0x112, 0xF100, 32)
