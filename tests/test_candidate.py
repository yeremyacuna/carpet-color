"""Integration checks using only an isolated local profile and disposable targets."""

import os
import sys
import tempfile
import time
import unittest
import uuid
import winreg
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image, ImageChops

from src.core import menu
from src.core.app_state import AppState, SCALE_OPTIONS
from src.core.folder_manager import FolderManager as F, _journal, _unlink_owned
from src.core.icon_generator import FolderIconGenerator as Icons, _ico, _render
from src.core.palette import PALETTE
from src.core.windows_files import identity
from src.ui.main_window import MainWindow


class CandidateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="color-fold-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'profile').mkdir()
        profile = patch.dict(os.environ, LOCALAPPDATA=str(self.root / "profile"))
        profile.start()
        self.addCleanup(profile.stop)
        self.folder = self.root / "Árbol & 日本語"
        self.folder.mkdir()
        self.ini = self.folder / "desktop.ini"
        self.file = self.folder / "sample.txt"
        self.file.write_bytes(b"preserve")

    def apply(self, color="#14B8A6", **kwargs):
        result = F.apply_color(str(self.folder), color, **kwargs)
        self.assertTrue(result.success, result.error)
        return result

    def test_external_recovery_and_manual_cleanup(self):
        flags = self.folder.stat().st_file_attributes
        for color in ("#EF4444", "#14B8A6"):
            result = self.apply(color)
            self.assertEqual(set(self.folder.iterdir()), {self.file, self.ini, result.icon_path})
            self.assertTrue((_journal(self.folder) / "state.json").exists())
            self.assertIn(result.icon_path.name, self.ini.read_text("utf-16"))
            self.assertEqual(F.current_style(self.folder), [color, ""])
        _unlink_owned(self.ini, identity(self.ini.stat()))
        self.assertIsNone(F.current_style(self.folder))
        self.assertTrue(F.restore_folder(str(self.folder)).success)
        self.assertEqual(list(self.folder.iterdir()), [self.file])
        self.assertEqual(self.folder.stat().st_file_attributes, flags)
        self.assertFalse(_journal(self.folder).exists())

    def test_undo_color_emoji_and_restore(self):
        original = b"[.ShellClassInfo]\r\nIconFile=old.ico\r\n"
        self.ini.write_bytes(original)
        first = self.apply(emoji="⭐")
        second = self.apply("#F472B6")
        self.assertFalse(F.undo(first.undo).success)
        undone = F.undo(second.undo)
        self.assertTrue(undone.success, undone.error)
        self.assertEqual(F.current_style(self.folder), ["#14B8A6", "⭐"])
        with Image.open(undone.icon_path) as ico:
            frame = ico.ico.getimage((256, 256))
            self.assertIsNone(ImageChops.difference(frame, Icons.preview("#14B8A6", "⭐")).getbbox())
        restored = F.restore_folder(str(self.folder))
        self.assertEqual(self.ini.read_bytes(), original)
        self.assertTrue(F.undo(restored.undo).success)
        self.assertTrue(F.restore_folder(str(self.folder)).success)
        self.assertEqual(self.ini.read_bytes(), original)

    def test_external_icon_edit_rejected(self):
        result = self.apply()
        with result.icon_path.open("ab") as file:
            file.write(b"external")
        self.assertFalse(F.undo(result.undo).success)
        self.assertFalse(F.restore_folder(str(self.folder)).success)
        self.assertTrue(result.icon_path.read_bytes().endswith(b"external"))

    def test_rename_validation_and_collision(self):
        key = identity(self.folder.stat())
        for name in ("CON", "NUL.txt", "LPT1", "../other", "foo.", "foo ", "bad:name", "a/b", ""):
            with self.assertRaises(ValueError):
                F.rename(str(self.folder), name, key)
        self.apply()
        (self.root / "Already").mkdir()
        with self.assertRaises(FileExistsError):
            F.rename(str(self.folder), "Already", key)
        target = F.rename(str(self.folder), "Estudio 漢字", key)
        self.assertEqual(F.current_style(target), ["#14B8A6", ""])
        self.assertTrue(F.restore_folder(str(target)).success)
        self.assertEqual((target / self.file.name).read_bytes(), b"preserve")

    def test_preferences_history_and_favorites(self):
        state = AppState()
        state.settings.language = "es"
        state.settings.collapsed = True
        state.settings.appearance_mode = "light"
        state.settings.ui_scale = "125%"
        state.set_favorite("14b8a6", "Mint")
        state.set_favorite("#14B8A6", "Menta")
        state.record_color_application(self.folder, "#3B82F6")
        state.record_color_application(self.folder, "#14B8A6")
        state = AppState()
        self.assertEqual(state.favorites, {"#14B8A6": "Menta"})
        self.assertEqual(len(state.history), 1)
        self.assertEqual(state.settings.language, "es")
        self.assertEqual(state.settings.ui_scale, "125%")
        self.assertTrue(state.settings.collapsed)
        state.clear_history()
        state.set_favorite("#14B8A6", None)
        self.assertFalse(AppState().favorites or AppState().history)
        self.assertTrue(self.file.exists())

    def test_palette_and_cache(self):
        self.assertEqual(len(set(item[2] for item in PALETTE)), 30)
        for en, es, color in PALETTE:
            self.assertTrue(en and es)
            self.assertEqual(Icons.preview(color, size=48).size, (48, 48))
        self.assertLessEqual(_render.cache_info().currsize, 16)
        self.assertLessEqual(_ico.cache_info().currsize, 8)

    def test_menu_registration_and_foreign_entry(self):
        key = "Software\\CarpetColorTest-" + uuid.uuid4().hex
        with patch.object(menu, "KEY", key), patch.object(sys, "frozen", True, create=True):
            try:
                menu.configure(True, "en")
                self.assertTrue(menu.enabled())
                self.assertEqual(menu._read(key)[0]["MUIVerb"][0], "Change Color")
                menu.configure(True, "es")
                self.assertEqual(menu._read(key)[0]["MUIVerb"][0], "Cambiar color")
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key + "\\Foreign"):
                    pass
                with self.assertRaises(OSError):
                    menu.configure(False, "es")
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key + "\\Foreign")
            finally:
                menu.configure(False, "es")
            self.assertFalse(menu.enabled())

    def test_window_actions_and_batch(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        self.assertTrue(window.dnd_available)
        other = self.root / "Other folder"
        other.mkdir()
        data = " ".join("{" + str(path) + "}" for path in (self.folder, self.folder, other, self.file))
        window.enter(None)
        window.leave(None)
        self.assertFalse(window.drag)
        window.enter(None)
        self.assertEqual(window.drop(SimpleNamespace(data=data)), "copy")
        self.assertEqual(len(window.folders), 2)
        window.preference("language", "es")
        window.preference("appearance_mode", "light")
        for value in SCALE_OPTIONS:
            window.set_scale(value)
            window.update()
        window.geometry("430x720")
        window.update()
        window.draw()
        self.assertTrue(window.compact)
        self.assertEqual(window.heading, "Inicio")
        window.geometry("1150x720")
        window.update()
        window.draw()
        self.assertFalse(window.compact)
        field = window.fields[0]
        field.delete(0, "end")
        field.insert(0, "#xyz")
        window.edit(SimpleNamespace(widget=field, keysym="z", state=0))
        self.assertNotIn("apply", window.body.actions)
        window.select("#FF0000")
        field = window.fields[2]
        field.delete(0, "end")
        field.insert(0, "128")
        window.edit(SimpleNamespace(widget=field, keysym="8", state=0))
        self.assertEqual(window.color, "#FF8000")
        self.assertEqual(window.fields[0].get(), "#FF8000")
        other.rename(self.root / "Moved")
        other.mkdir()
        window.run("apply")
        self.finish(window)
        self.assertEqual(window.results[other][1], "error")
        self.assertEqual(F.current_style(self.folder), ["#FF8000", ""])
        self.assertFalse((other / "desktop.ini").exists())
        window.run("undo")
        self.finish(window)
        self.assertFalse(self.ini.exists())
        self.assertEqual(self.file.read_bytes(), b"preserve")

    def test_multi_undo_cancel_and_zoom(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        other = self.root / "Second"
        other.mkdir()
        for folder in (self.folder, other):
            window._set_folder(str(folder))
        window.body.focus_force()
        window.body.event_generate("<Control-MouseWheel>", delta=120)
        self.assertEqual(window.settings.ui_scale, "110%")
        window.body.event_generate("<Control-minus>")
        self.assertEqual(window.settings.ui_scale, "100%")
        window.run("apply")
        self.finish(window)
        self.assertEqual(len(window.undo), 2)
        window.run("undo")
        self.finish(window)
        self.assertFalse(self.ini.exists() or (other / "desktop.ini").exists())
        window.run("apply")
        window.cancel()
        self.finish(window)
        self.assertTrue(self.ini.exists())
        self.assertFalse((other / "desktop.ini").exists())
        window.run("undo")
        self.finish(window)
        self.assertFalse(self.ini.exists())

    def finish(self, window):
        until = time.monotonic() + 10
        while window.busy and time.monotonic() < until:
            window.update()
            time.sleep(.01)
        self.assertFalse(window.busy)
