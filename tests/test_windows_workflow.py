from __future__ import annotations

import ctypes
import os
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops

from src.core.app_state import AppState
from src.core import folder_manager as fm
from src.core.icon_generator import (
    FolderIconGenerator, ICON_SIZES, IconGenerationError, _windows_folder_frames, normalize_hex_color,
)


class HexTests(unittest.TestCase):
    def test_hex(self):
        self.assertEqual(normalize_hex_color(" 3b82f6 "), "#3B82F6")
        for value in ("", "#fff", "#12345678", "#12345Z"):
            with self.subTest(value=value), self.assertRaises(IconGenerationError):
                normalize_hex_color(value)


@unittest.skipUnless(os.name == "nt" and os.environ.get("CARPET_COLOR_TEST_ROOT"),
                     "Set CARPET_COLOR_TEST_ROOT to a fresh Windows QA directory.")
class WindowsTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(os.environ["CARPET_COLOR_TEST_ROOT"]) / f"Árbol 日本語 {uuid.uuid4().hex[:10]}"
        self.folder.mkdir()
        self.ini = self.folder / fm.INI

    def apply(self, color="#3B82F6"):
        result = fm.FolderManager.apply_color(str(self.folder), color)
        self.assertTrue(result.success, result.error)
        self.assertIsNotNone(result.icon_path)
        return result

    def restore(self):
        result = fm.FolderManager.restore_folder(str(self.folder))
        self.assertTrue(result.success, result.error)
        return result

    def test_ico_exact_alpha_all_sizes_and_native_small_frames(self):
        self.assertTrue({16, 24, 32, 48, 256}.issubset(_windows_folder_frames()))
        icon = self.apply().icon_path
        with Image.open(icon) as output:
            self.assertEqual(output.ico.sizes(), {(s, s) for s in ICON_SIZES})
            for size in ICON_SIZES:
                with self.subTest(size=size):
                    base = FolderIconGenerator.load_base_image(size)
                    colored = output.ico.getimage((size, size))
                    self.assertIsNone(ImageChops.difference(base.getchannel("A"), colored.getchannel("A")).getbbox())
                    self.assertIsNotNone(ImageChops.difference(base.convert("RGB"), colored.convert("RGB")).getbbox())
        self.restore()

    def test_special_attributes_unicode_and_existing_customization(self):
        original = ("; Preserve this comment\r\n[.ShellClassInfo]\r\nInfoTip=Proyecto Japón\r\n"
                    "IconFile=old.ico\r\nIconIndex=0\r\n[ViewState]\r\nMode=1\r\n").encode("utf-16")
        self.ini.write_bytes(original)
        legacy_icon = self.folder / ".carpet-color.ico"
        legacy_icon.write_bytes(b"unowned icon placeholder")
        stream = self.ini.with_name("desktop.ini:fixture")
        stream.write_bytes(b"fixture NTFS stream")
        fm._set_attrs(self.ini, fm._attrs(self.ini) | fm.HIDDEN | fm.SYSTEM | fm.READONLY)
        fm._set_attrs(self.folder, fm._attrs(self.folder) | fm.SYSTEM)
        attrs = fm._attrs(self.ini), fm._attrs(self.folder)
        mtime = self.ini.stat().st_mtime_ns
        first = self.apply()
        text = self.ini.read_text(encoding="utf-16")
        self.assertIn("InfoTip=Proyecto Japón", text)
        self.assertIn("[ViewState]", text)
        self.assertNotIn("IconFile=old.ico", text)
        self.assertIn(first.icon_path.name, text)
        self.assertEqual(stream.read_bytes(), b"fixture NTFS stream")
        second = self.apply("#14B8A6")
        self.assertNotEqual(first.icon_path, second.icon_path)
        self.assertFalse(first.icon_path.exists())
        self.restore()
        self.assertEqual(self.ini.read_bytes(), original)
        self.assertEqual(self.ini.stat().st_mtime_ns, mtime)
        self.assertEqual(stream.read_bytes(), b"fixture NTFS stream")
        self.assertEqual((fm._attrs(self.ini), fm._attrs(self.folder)), attrs)
        self.assertEqual(legacy_icon.read_bytes(), b"unowned icon placeholder")
        self.assertFalse((self.folder / fm.STATE_DIR).exists())
        self.restore()

    def test_rollback_on_failed_folder_attributes_first_apply(self):
        original = b"[.ShellClassInfo]\r\nInfoTip=Fixture\r\n"
        self.ini.write_bytes(original)
        initial = fm._attrs(self.folder)
        setter = fm._set_attrs

        def deny_folder_attrs(path, value):
            if path == self.folder and value & fm.READONLY:
                raise PermissionError("Injected permission failure")
            setter(path, value)

        with patch.object(fm, "_set_attrs", side_effect=deny_folder_attrs):
            failure = fm.FolderManager.apply_color(str(self.folder), "#3B82F6")
        self.assertFalse(failure.success)
        self.assertIn("permission failure", failure.error)
        self.assertEqual(self.ini.read_bytes(), original)
        self.assertEqual(fm._attrs(self.folder), initial)
        self.assertFalse((self.folder / fm.STATE_DIR).exists())

    def test_rollback_on_failed_repeat_and_restore(self):
        existing = self.apply()
        active = self.ini.read_bytes()
        writer = fm._write_json

        def deny_commit(path, value):
            if path.name == "state.json":
                raise PermissionError("Injected commit failure")
            writer(path, value)

        with patch.object(fm, "_write_json", side_effect=deny_commit):
            for operation in (
                lambda: fm.FolderManager.apply_color(str(self.folder), "#14B8A6"),
                lambda: fm.FolderManager.restore_folder(str(self.folder)),
            ):
                result = operation()
                self.assertFalse(result.success)
                self.assertEqual(self.ini.read_bytes(), active)
                self.assertTrue(existing.icon_path.exists())
                self.assertEqual(list(existing.icon_path.parent.glob("*.ico")), [existing.icon_path])
        self.restore()
        self.assertFalse(self.ini.exists())

    def test_interrupted_change_recovers_on_next_operation(self):
        first = self.apply()

        def interrupted(_path, _data):
            raise KeyboardInterrupt

        with patch.object(fm, "_restore_ini", side_effect=interrupted), self.assertRaises(KeyboardInterrupt):
            fm.FolderManager.apply_color(str(self.folder), "#0EA5E9")
        self.assertTrue((self.folder / fm.STATE_DIR / "pending.json").exists())
        repeated = self.apply("#14B8A6")
        self.assertNotEqual(first.icon_path, repeated.icon_path)
        self.assertEqual(list(repeated.icon_path.parent.glob("*.ico")), [repeated.icon_path])
        self.restore()

    def test_unowned_state_and_external_changes_are_preserved(self):
        (self.folder / fm.STATE_DIR).mkdir()
        untouched = self.folder / fm.STATE_DIR / "user.txt"
        untouched.write_bytes(b"fixture in reserved location")
        self.assertFalse(fm.FolderManager.apply_color(str(self.folder), "#3B82F6").success)
        self.assertEqual(untouched.read_bytes(), b"fixture in reserved location")
        self.folder = self.folder / "Managed folder"
        self.folder.mkdir()
        self.ini = self.folder / fm.INI
        self.apply()
        fm._set_attrs(self.ini, fm._attrs(self.ini) & ~(fm.HIDDEN | fm.SYSTEM))
        self.ini.write_bytes(b"[.ShellClassInfo]\r\nInfoTip=external edit")
        self.assertFalse(fm.FolderManager.restore_folder(str(self.folder)).success)
        self.assertEqual(self.ini.read_bytes(), b"[.ShellClassInfo]\r\nInfoTip=external edit")

    def test_missing_invalid_hex_and_unowned_ini_restore(self):
        self.ini.write_bytes(b"keep this unmanaged ini")
        self.restore()
        invalid = fm.FolderManager.apply_color(str(self.folder), "#bad")
        self.assertFalse(invalid.success)
        self.assertEqual(self.ini.read_bytes(), b"keep this unmanaged ini")
        self.assertFalse((self.folder / fm.STATE_DIR).exists())
        for path in ("", str(self.ini), str(self.folder / "missing")):
            self.assertFalse(fm.FolderManager.apply_color(path, "#3B82F6").success)

    def test_actual_windows_share_denial_preserves_ini(self):
        self.ini.write_bytes(b"[.ShellClassInfo]\r\nInfoTip=locked by separate handle")
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateFileW.argtypes = (ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
                                       ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p)
        kernel.CreateFileW.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
        handle = kernel.CreateFileW(str(self.ini), 0x80000000, 1, None, 3, 128, None)
        self.assertNotEqual(handle, ctypes.c_void_p(-1).value)
        try:
            result = fm.FolderManager.apply_color(str(self.folder), "#3B82F6")
            self.assertFalse(result.success)
            self.assertEqual(self.ini.read_bytes(), b"[.ShellClassInfo]\r\nInfoTip=locked by separate handle")
        finally:
            kernel.CloseHandle(handle)
        self.apply()
        self.restore()

    def test_two_apply_requests_keep_one_active_icon(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda color: fm.FolderManager.apply_color(str(self.folder), color),
                                    ("#3B82F6", "#14B8A6")))
        self.assertTrue(all(result.success for result in results), results)
        journal = self.folder / fm.STATE_DIR
        self.assertEqual(len(list(journal.glob("*.ico"))), 1)
        self.restore()

    def test_external_edit_during_render_keeps_original_and_clears_journal(self):
        old = b"[.ShellClassInfo]\r\nInfoTip=before"
        new = b"[.ShellClassInfo]\r\nInfoTip=edited externally"
        self.ini.write_bytes(old)
        generate = FolderIconGenerator.generate

        def render_and_edit(*args, **kwargs):
            result = generate(*args, **kwargs)
            self.ini.write_bytes(new)
            return result

        with patch.object(FolderIconGenerator, "generate", side_effect=render_and_edit):
            result = fm.FolderManager.apply_color(str(self.folder), "#3B82F6")
        self.assertFalse(result.success)
        self.assertEqual(self.ini.read_bytes(), new)
        self.assertFalse((self.folder / fm.STATE_DIR).exists())
        self.apply()
        self.restore()
        self.assertEqual(self.ini.read_bytes(), new)

    def test_legacy_preferences(self):
        path = self.folder / "state-fixture.json"
        path.write_text('{"settings":{"ui_scale":"125%","icon_scale_percent":90},'
                        '"recent_colors":["bad","0ea5e9"]}', encoding="utf-8")
        app_state = AppState(path)
        self.assertEqual(app_state.settings.ui_scale, "125%")
        self.assertEqual(app_state.recent_colors, ["#0EA5E9"])
        app_state.record_color_application(self.folder, "#14B8A6")
        self.assertEqual(AppState(path).recent_colors, ["#14B8A6", "#0EA5E9"])


if __name__ == "__main__":
    unittest.main()
