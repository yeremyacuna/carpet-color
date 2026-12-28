from __future__ import annotations

import ctypes
import os
import stat
import subprocess
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock, patch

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
        setter = fm._set_folder_readonly

        def deny_folder_attrs(path, before, after):
            if path == self.folder and after:
                raise PermissionError("Injected permission failure")
            setter(path, before, after)

        with patch.object(fm, "_set_folder_readonly", side_effect=deny_folder_attrs):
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

        def deny_commit(path, value, **kwargs):
            if path.name == "state.json":
                raise PermissionError("Injected commit failure")
            writer(path, value, **kwargs)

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

        def interrupted(_path, _data, _expected):
            raise KeyboardInterrupt

        with patch.object(fm, "_restore_ini", side_effect=interrupted), self.assertRaises(KeyboardInterrupt):
            fm.FolderManager.apply_color(str(self.folder), "#0EA5E9")
        self.assertTrue((fm._journal_for(self.folder) / "pending.json").exists())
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
        journal = fm._journal_for(self.folder)
        self.assertEqual(len(list(self.folder.glob("*.ico"))), 1)
        self.assertEqual(list(journal.glob("*.ico")), [])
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

    def test_protected_roots_and_system_directories_are_validation_only(self):
        system_root = Path(os.environ["SystemRoot"])
        for target in (Path(system_root.anchor), system_root, system_root / "System32",
                       Path(os.environ["ProgramFiles"]), Path(os.environ["ProgramData"])):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "volume root|protected"):
                fm.FolderManager._validate_folder(str(target))
        self.assertEqual(fm.FolderManager._validate_folder(str(self.folder)), self.folder)

    def test_junction_target_ancestor_and_state_collision(self):
        target = self.folder / "Plain target"
        target.mkdir()
        nested = target / "Nested"
        nested.mkdir()
        unrelated = target / "user.ini"
        unrelated.write_bytes(b"untouched")
        attrs = unrelated.stat().st_file_attributes
        for junction in (self.folder / "Alias", self.folder / fm.STATE_DIR):
            command = ["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(target)]
            subprocess.run(command, check=True, capture_output=True)
        for selected in (self.folder / "Alias", self.folder / "Alias" / "Nested", self.folder):
            self.assertFalse(fm.FolderManager.apply_color(str(selected), "#3B82F6").success)
        with self.assertRaises(OSError):
            alias = self.folder / "Alias"
            fm._unlink_owned(alias, fm.identity(alias.lstat()), directory=True)
        self.assertTrue(alias.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        self.assertEqual(unrelated.read_bytes(), b"untouched")
        self.assertEqual(unrelated.stat().st_file_attributes, attrs)
        self.assertFalse((nested / fm.INI).exists())

    def test_unlink_refuses_hardlinks_and_unrecorded_regular_files(self):
        owned = self.folder / "owned.ico"
        owned.write_bytes(b"owned fixture")
        token = fm.identity(owned.lstat())
        fm._set_attrs(owned, fm._attrs(owned) | fm.HIDDEN | fm.READONLY)
        flags = fm._attrs(owned)
        alias = self.folder / "other.ico"
        os.link(owned, alias)
        with self.assertRaises(OSError):
            fm._unlink_owned(owned, token)
        with self.assertRaises(OSError):
            fm._unlink_owned(alias, None)
        self.assertEqual(alias.read_bytes(), b"owned fixture")
        self.assertEqual(fm._attrs(owned), flags)
        self.assertEqual(fm._attrs(alias), flags)

    def test_unlink_rejects_file_reparse_tag_before_native_delete(self):
        from src.core import windows_files

        path = self.folder / "reparse-file.ico"
        path.write_bytes(b"fixture for the reparse guard")
        info = path.lstat()
        reparse = Mock(wraps=info)
        reparse.st_mode = info.st_mode
        reparse.st_file_attributes = info.st_file_attributes | stat.FILE_ATTRIBUTE_REPARSE_POINT
        with patch.object(windows_files.os, "fstat", return_value=reparse), \
             patch.object(windows_files, "_set_info") as delete:
            with self.assertRaisesRegex(OSError, "without links"):
                fm._unlink_owned(path, fm.identity(info))
            delete.assert_not_called()
        self.assertEqual(path.read_bytes(), b"fixture for the reparse guard")

    def test_unlink_refuses_symlink_even_with_recorded_identity(self):
        own = self.folder / "owned.ico"
        own.write_bytes(b"owner")
        original = self.folder / "kept.ico"
        own.rename(original)
        alias_target = self.folder / "unrelated.txt"
        alias_target.write_bytes(b"not owned")
        flags = fm._attrs(alias_target)
        try:
            own.symlink_to(alias_target)
        except OSError as error:
            if error.winerror == 1314:
                self.skipTest("File symlink creation is restricted on this system.")
            raise
        with self.assertRaises(OSError):
            fm._unlink_owned(own, fm.identity(own.lstat()))
        self.assertTrue(own.is_symlink())
        self.assertEqual(alias_target.read_bytes(), b"not owned")
        self.assertEqual(fm._attrs(alias_target), flags)

    def test_restore_preserves_replacement_icon_and_identical_replacement_ini(self):
        icon = self.apply().icon_path
        original_icon = icon.read_bytes()
        icon.rename(self.folder / "original.ico")
        icon.write_bytes(original_icon)
        fm._set_attrs(icon, fm._attrs(icon) | fm.HIDDEN | fm.READONLY)
        attrs = fm._attrs(icon)
        result = fm.FolderManager.restore_folder(str(self.folder))
        self.assertFalse(result.success)
        self.assertEqual(icon.read_bytes(), original_icon)
        self.assertEqual(fm._attrs(icon), attrs)
        other = self.folder / "Other fixture"
        other.mkdir()
        self.folder = other
        self.ini = other / fm.INI
        self.apply()
        data = self.ini.read_bytes()
        flags = fm._attrs(self.ini)
        self.ini.rename(other / "initial.ini")
        self.ini.write_bytes(data)
        fm._set_attrs(self.ini, flags)
        self.assertFalse(fm.FolderManager.restore_folder(str(other)).success)
        self.assertEqual((self.ini.read_bytes(), fm._attrs(self.ini)), (data, flags))

    def test_external_attributes_during_render_are_preserved(self):
        original = b"[.ShellClassInfo]\r\nInfoTip=fixture"
        self.ini.write_bytes(original)
        generate = FolderIconGenerator.generate

        def render_and_set_attributes(*args, **kwargs):
            result = generate(*args, **kwargs)
            fm._set_attrs(self.ini, fm._attrs(self.ini) | fm.HIDDEN)
            fm._set_attrs(self.folder, fm._attrs(self.folder) | fm.SYSTEM)
            return result

        with patch.object(FolderIconGenerator, "generate", side_effect=render_and_set_attributes):
            result = fm.FolderManager.apply_color(str(self.folder), "#3B82F6")
        self.assertFalse(result.success)
        self.assertEqual(self.ini.read_bytes(), original)
        self.assertTrue(fm._attrs(self.ini) & fm.HIDDEN)
        self.assertTrue(fm._attrs(self.folder) & fm.SYSTEM)
        self.assertFalse((self.folder / fm.STATE_DIR).exists())

    def test_readonly_change_by_another_writer_is_not_rolled_back(self):
        setter = fm._set_folder_readonly

        def set_external_flag(folder, before, after):
            fm._set_attrs(folder, fm._attrs(folder) | fm.READONLY | fm.SYSTEM)
            setter(folder, before, after)

        with patch.object(fm, "_set_folder_readonly", side_effect=set_external_flag):
            result = fm.FolderManager.apply_color(str(self.folder), "#3B82F6")
        self.assertFalse(result.success)
        self.assertEqual(fm._attrs(self.folder) & (fm.READONLY | fm.SYSTEM), fm.READONLY | fm.SYSTEM)
        self.assertFalse(self.ini.exists())
        self.assertFalse((self.folder / fm.STATE_DIR).exists())

    def test_attributes_changed_during_ini_write_are_preserved(self):
        original = b"[.ShellClassInfo]\r\nInfoTip=fixture"
        self.ini.write_bytes(original)
        write = fm._write_ini_bytes
        changed = False

        def edit_attributes(stream, snapshot):
            nonlocal changed
            write(stream, snapshot)
            if not changed:
                changed = True
                fm.set_handle_attrs(stream.fileno(), fm._attrs(self.ini) | fm.READONLY)

        with patch.object(fm, "_write_ini_bytes", side_effect=edit_attributes):
            result = fm.FolderManager.apply_color(str(self.folder), "#3B82F6")
        self.assertFalse(result.success)
        self.assertEqual(self.ini.read_bytes(), original)
        self.assertTrue(fm._attrs(self.ini) & fm.READONLY)

    def test_foreign_pending_file_is_left_intact(self):
        active = self.apply()
        pending = fm._journal_for(self.folder) / "pending.json"
        pending.write_bytes(b'{"format":"unrelated record"}')
        fm._set_attrs(pending, fm._attrs(pending) | fm.HIDDEN | fm.READONLY)
        flags = fm._attrs(pending)
        self.assertFalse(fm.FolderManager.restore_folder(str(self.folder)).success)
        self.assertEqual(pending.read_bytes(), b'{"format":"unrelated record"}')
        self.assertEqual(fm._attrs(pending), flags)
        self.assertTrue(active.icon_path.is_file())


    def test_shell_refresh_archive_flag_is_covered_by_recovery(self):
        def interrupt(_folder, _resource):
            fm._set_attrs(self.ini, fm._attrs(self.ini) & ~fm.ARCHIVE)
            raise SystemExit("Simulated interruption after the native refresh")

        initial_attrs = fm._attrs(self.folder)
        with patch.object(fm, "refresh_owned_icon", side_effect=interrupt):
            with self.assertRaises(SystemExit):
                fm.FolderManager.apply_color(str(self.folder), "#3B82F6")
        self.assertTrue((fm._journal_for(self.folder) / "pending.json").exists())
        self.restore()
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assertEqual(fm._attrs(self.folder), initial_attrs)

    def test_native_refresh_skips_ambiguous_preexisting_ini(self):
        original = b"[.ShellClassInfo]\r\nInfoTip=Keep this configuration\r\n[.ShellClassInfo]\r\n"
        self.ini.write_bytes(original)
        with patch.object(fm, "refresh_owned_icon") as native:
            self.apply("#3B82F6")
        native.assert_not_called()
        self.restore()
        self.assertEqual(self.ini.read_bytes(), original)

    def test_native_refresh_of_regular_preexisting_ini_preserves_exact_original(self):
        raw = ("; fixture\r\n[.ShellClassInfo]\r\nInfoTip=Prueba 日本語\r\n"
               "IconResource=.\\Original.ico,0\r\n[ViewState]\r\nMode=\r\n").encode("utf-16")
        self.ini.write_bytes(raw)
        ads = self.folder / "desktop.ini:Fixture"
        ads.write_bytes(b"alternate stream")
        fm._set_attrs(self.ini, fm.HIDDEN | fm.SYSTEM | fm.READONLY)
        original = self.ini.stat()
        with patch.object(fm, "refresh_owned_icon", wraps=fm.refresh_owned_icon) as native:
            self.apply("#3B82F6")
        native.assert_called_once()
        self.restore()
        self.assertEqual(self.ini.read_bytes(), raw)
        self.assertEqual(self.ini.stat().st_ino, original.st_ino)
        self.assertEqual(self.ini.stat().st_file_attributes, original.st_file_attributes)
        self.assertEqual(ads.read_bytes(), b"alternate stream")
        self.assertEqual(list(self.folder.iterdir()), [self.ini])

    def test_native_only_repeat_undo_and_manual_cleanup(self):
        user = self.folder / "User file.txt"
        user.write_bytes(b"fixture")
        before = fm._attrs(self.folder)
        first = self.apply("#3B82F6")
        self.assertEqual({p.name for p in self.folder.iterdir()}, {"desktop.ini", "User file.txt", first.icon_path.name})
        self.assertEqual(first.icon_path.parent, self.folder)
        self.assertEqual(fm._attrs(first.icon_path) & (fm.HIDDEN | fm.SYSTEM), fm.HIDDEN | fm.SYSTEM)
        self.assertIn(f"IconResource=.\\{first.icon_path.name},0", self.ini.read_text(encoding="utf-16"))
        self.assertFalse((self.folder / fm.STATE_DIR).exists())
        self.assertEqual(list(self.folder.glob("*.json")), [])
        second = self.apply("#F472B6")
        self.assertFalse(first.icon_path.exists())
        stale = fm.FolderManager.undo_folder(str(self.folder), expected_revision=first.revision)
        self.assertFalse(stale.success)
        result = fm.FolderManager.undo_folder(str(self.folder), expected_revision=second.revision)
        self.assertTrue(result.success, result.error)
        self.assertEqual(fm.FolderManager.folder_status(str(self.folder)), ("Applied", "#3B82F6"))
        fm._unlink_owned(self.ini, fm._snapshot(self.ini)["id"])
        self.restore()
        self.assertEqual(list(self.folder.iterdir()), [user])
        self.assertEqual(user.read_bytes(), b"fixture")
        self.assertEqual(fm._attrs(self.folder), before)
        self.assertFalse(fm._journal_for(self.folder).exists())

    def test_undo_restore_and_rename_without_overwrite(self):
        user = self.folder / "original.txt"
        user.write_text("fixture", encoding="utf-8")
        self.apply("#14B8A6")
        restored = self.restore()
        self.assertIsNotNone(restored.revision)
        status = fm.FolderManager.undo_folder(str(self.folder), expected_revision=restored.revision)
        self.assertTrue(status.success, status.error)
        other = self.folder.with_name("Collision " + uuid.uuid4().hex[:7])
        other.mkdir()
        self.assertFalse(fm.FolderManager.rename_folder(str(self.folder), other.name).success)
        for name in ("CON", "bad:name", "trailing."):
            self.assertFalse(fm.FolderManager.rename_folder(str(self.folder), name).success)
        renamed = fm.FolderManager.rename_folder(str(self.folder), "Studio " + uuid.uuid4().hex[:8])
        self.assertTrue(renamed.success, renamed.error)
        self.assertEqual(fm.FolderManager.folder_status(str(renamed.folder_path)), ("Applied", "#14B8A6"))
        self.assertTrue((renamed.folder_path / user.name).is_file())
        self.assertTrue(fm.FolderManager.restore_folder(str(renamed.folder_path)).success)

    def test_emoji_is_separate_and_favorites_persist(self):
        normal = FolderIconGenerator.preview("#3B82F6")
        stamped = FolderIconGenerator.preview("#3B82F6", "⭐")
        self.assertIsNotNone(ImageChops.difference(normal.convert("RGB"), stamped.convert("RGB")).getbbox())
        self.assertEqual(normal.getchannel("A").tobytes(), stamped.getchannel("A").tobytes())
        applied = fm.FolderManager.apply_color(str(self.folder), "#3B82F6", emoji="⭐")
        self.assertTrue(applied.success, applied.error)
        self.restore()
        config = self.folder / "favorite-fixture.json"
        state = AppState(config)
        state.settings.appearance_mode = "light"
        state.settings.language = "es"
        state.settings.sidebar_collapsed = True
        state.settings.ui_scale = "125%"
        state.remember_favorite("3b82f6", "Azul")
        state.remember_favorite("#3B82F6", "Cielo")
        loaded = AppState(config)
        self.assertEqual(loaded.favorites, {"#3B82F6": "Cielo"})
        self.assertEqual((loaded.settings.language, loaded.settings.ui_scale, loaded.settings.appearance_mode),
                         ("es", "125%", "light"))
        self.assertTrue(loaded.settings.sidebar_collapsed)

    def test_app_owned_registry_command_isolated_and_reversible(self):
        import sys
        import winreg
        from src.core import explorer_menu

        key = rf"Software\CarpetColor_QA_{uuid.uuid4().hex}"
        try:
            explorer_menu.set_enabled(True, "es", path=key, executable=sys.executable, notify=False)
            self.assertTrue(explorer_menu.enabled(key))
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as registered:
                self.assertEqual(winreg.QueryValueEx(registered, "MUIVerb")[0], "Cambiar color")
                self.assertEqual(winreg.QueryValueEx(registered, "MultiSelectModel")[0], "Single")
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key + r"\shell\00\command") as command:
                self.assertIn('"%1"', winreg.QueryValueEx(command, "")[0])
        finally:
            if explorer_menu.enabled(key):
                explorer_menu.set_enabled(False, path=key, notify=False)
        with self.assertRaises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, key)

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
