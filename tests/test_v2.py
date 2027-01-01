"""V2 regression coverage with isolated user settings and disposable targets."""

import hashlib
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops
from src import __version__

from src.core import appearance, branding, updates
from src.core.app_state import AppState
from src.core.palette import SWATCHES
from src.core.symbols import EMOJIS, emoji_image, recolor, visible_artwork
from src.core.folder_manager import FolderManager
from src.core.icon_generator import FolderIconGenerator
from src.core.symbols import SYMBOLS, import_symbol
from src.ui.main_window import MainWindow


class V2Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        profile = patch.dict(os.environ, LOCALAPPDATA=temp.name)
        profile.start()
        self.addCleanup(profile.stop)

    def test_theme_roundtrip_and_contrast(self):
        path = self.root / "theme.json"
        for name in appearance.PRESETS:
            for dark in (False, True):
                colors = appearance.preset(name, dark)
                theme = dict(version=1, colors=colors, compact=False, sync=False, square=True)
                resolved = appearance.resolve(theme, {})
                for key in ("bg", "inset", "card"):
                    self.assertGreaterEqual(appearance.ratio(resolved["text"], resolved[key]), 4.5)
        appearance.export(path, theme)
        self.assertEqual(appearance.load(path), theme)
        with self.assertRaises(FileExistsError):
            appearance.export(path, theme)
        for invalid in ({**theme, "path": "file"}, {**theme, "version": 2},
                        {**theme, "colors": {**colors, "bg": "#bad"}}):
            with self.assertRaises(ValueError):
                appearance.validate(invalid)
        theme["colors"] = dict.fromkeys(appearance.FIELDS, "#FFFFFF")
        resolved = appearance.resolve(theme, {})
        self.assertGreaterEqual(appearance.ratio(resolved["text"], resolved["card"]), 4.5)

    def test_symbol_frames_and_custom_image(self):
        source = self.root / "original.png"
        picture = Image.new("RGBA", (300, 120), (0, 0, 0, 0))
        picture.paste("#F472B6", (40, 20, 260, 100))
        picture.save(source)
        before = source.read_bytes()
        custom = import_symbol(source)
        for mark in (*SYMBOLS, custom):
            output = self.root / "result.ico"
            FolderIconGenerator.generate("#3B82F6", output, emoji=mark)
            with Image.open(output) as ico:
                for size in (16, 32, 48, 64, 256):
                    frame = FolderIconGenerator.preview("#3B82F6", mark, size)
                    self.assertEqual(ico.ico.getimage((size, size)).tobytes(), frame.tobytes())
                    base = FolderIconGenerator.preview("#3B82F6", size=size)
                    self.assertIsNotNone(ImageChops.difference(frame.convert("RGB"), base.convert("RGB")).getbbox())
                    self.assertEqual(frame.getchannel("A").tobytes(), base.getchannel("A").tobytes())
        self.assertEqual(before, source.read_bytes())
        folder = self.root / "Studio"
        folder.mkdir()
        result = FolderManager.apply_color(str(folder), "#3B82F6", emoji=custom)
        self.assertTrue(result.success, result.error)
        self.assertEqual(FolderManager.current_style(folder), ["#3B82F6", custom])
        self.assertTrue(FolderManager.restore_folder(str(folder)).success)
        self.assertFalse(list(folder.iterdir()))
        bad = self.root / "bad.png"
        bad.write_bytes(b"invalid")
        with self.assertRaises(OSError):
            import_symbol(bad)
        Image.new("RGB", (4097, 1)).save(bad)
        with self.assertRaises(ValueError):
            import_symbol(bad)

    def test_dark_folder_rim_and_large_frames(self):
        icon = self.root / "navy.ico"
        FolderIconGenerator.generate("#172575", icon)
        with Image.open(icon) as image:
            for size in (160, 192, 224, 256):
                frame = image.ico.getimage((size, size))
                self.assertEqual(frame.tobytes(), FolderIconGenerator.preview("#172575", size=size).tobytes())
            self.assertGreater(frame.getpixel((50, 74))[1] - frame.getpixel((50, 73))[1], 55)

    def test_emoji_library_and_symbol_tint(self):
        for character in EMOJIS:
            mark = emoji_image(character)
            self.assertTrue(visible_artwork(mark).getbbox())
        mark = recolor("♥", "#FDE047")
        image = visible_artwork(mark)
        self.assertTrue(any(pixel[:3] == (253, 224, 71) and pixel[3] > 240 for pixel in image.getdata()))
        state = AppState()
        state.settings.symbol_color = "#FDE047"
        state.remember_image(mark)
        state.images[mark] = 3
        state.save()
        restored = AppState()
        self.assertEqual(restored.images, {mark: 3})
        self.assertEqual(restored.settings.symbol_color, "#FDE047")
        self.assertEqual(len({color for _, _, color in SWATCHES}), 36)
        self.assertIn(("Black", "Negro", "#000000"), SWATCHES)

    def test_embedded_picker_and_help(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        window.navigate(5)
        window.body.actions["bg"][0]()
        self.assertIn("accept_color", window.body.actions)
        window.theme_hex.delete(0, "end")
        window.theme_hex.insert(0, "#123456")
        window.body.actions["accept_color"][0]()
        self.assertEqual(window.theme["bg"], "#123456")
        window.body.actions["save"][0]()
        self.assertEqual(appearance.load(window.theme_path)["colors"]["bg"], "#123456")
        window.navigate(4)
        self.assertIn("support", window.body.actions)
        self.assertNotIn("back", window.body.actions)
        self.assertIn("fullscreen", window.topbar.actions)
        self.assertNotIn("fullscreen", window.nav.actions)

    def test_logo_variants(self):
        for name in branding.VARIANTS:
            with Image.open(branding.resource_path(f"assets/icons/fold/{name}.png")) as source:
                self.assertEqual(source.size, (2048, 2048))
                self.assertEqual(source.mode, "RGBA")
                self.assertEqual(source.getpixel((0, 0))[3], 0)
            icon = branding.icon_file(self.root, name)
            with Image.open(icon) as image:
                self.assertEqual(len(image.ico.sizes()), 18)
                self.assertIn((24, 24), image.ico.sizes())
                self.assertIn((256, 256), image.ico.sizes())
                self.assertIn((16, 16), image.ico.sizes())
                self.assertTrue(image.ico.getimage((256, 256)).getbbox())

    def test_window_icons_use_separate_native_handles(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        icons = window.window_icons
        hwnd = icons.user.GetParent(window.winfo_id())
        for variant in branding.VARIANTS:
            window.select_logo(variant)
            window.update()
            handles = [icons.user.SendMessageW(hwnd, 0x7f, kind, 0) for kind in (0, 1)]
            self.assertEqual(handles, icons.handles)
            self.assertTrue(all(handles))
            self.assertNotEqual(*handles)

    def test_inline_gallery_and_sharp_undo(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        window.body.actions["face16"][0]()
        self.assertEqual(window.emoji, emoji_image("🎮"))
        window.body.actions["emoji1"][0]()
        window.body.actions["ink4"][0]()
        self.assertEqual(window.emoji, recolor("⭐", "#FDE047"))
        window.body.actions["sharp"][0]()
        self.assertTrue(window.settings.sharp)
        self.assertTrue(AppState().settings.sharp)
        path = self.root / "Studio"
        path.mkdir()
        first = FolderManager.apply_color(str(path), "#84CC16", emoji=window.emoji, sharp=True)
        self.assertTrue(first.success, first.error)
        expected = first.icon_path.read_bytes()
        second = FolderManager.apply_color(str(path), "#EF4444")
        self.assertTrue(second.success, second.error)
        undone = FolderManager.undo(second.undo)
        self.assertTrue(undone.success, undone.error)
        self.assertEqual(undone.icon_path.read_bytes(), expected)
        self.assertTrue(FolderManager.restore_folder(str(path)).success)
        window.navigate(4)
        self.assertIn("check", window.body.actions)
        window.navigate(0)
        self.assertFalse({"emojis", "symbol_color", "custom"} & window.body.actions.keys())
        self.assertIn("import_image", window.body.actions)

    def test_responsive_palette_and_recents(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.geometry("1150x600")
        window.update()
        window.navigate(5)
        window.body.actions["preset4"][0]()
        self.assertEqual(window.bar.cget("button_color"), window.theme["accent"])
        self.assertEqual(window.bar.cget("fg_color"), window.theme["bg"])
        for variant in branding.VARIANTS:
            self.assertIn("logo_"+variant, window.body.actions)
        window.body.actions["logo_original"][0]()
        self.assertEqual(AppState().settings.logo, "original")
        window.body.actions["square"][0]()
        shape = window.body.actions["logo_original"][1]
        self.assertEqual(window.body.itemcget(shape, "smooth"), "0")
        window.body.actions["square"][0]()
        shape = window.body.actions["logo_original"][1]
        self.assertEqual(window.body.itemcget(shape, "smooth"), "true")
        window.preference("remember_history", False)
        window.app_state.record_color_application(self.root, "#84CC16")
        window.navigate(2)
        self.assertFalse(window.app_state.history)
        self.assertIn("recent0", window.body.actions)
        window.body.actions["empty_action"][0]()
        self.assertTrue(window.settings.remember_history)
        window.body.actions["recent0"][0]()
        self.assertEqual(window.color, "#84CC16")
        window.navigate(3)
        self.assertNotIn("about", window.body.actions)
        self.assertIn("nav5", window.nav.actions)
        self.assertEqual(window.body.type(window.body.find_withtag("remember_history")[-1]), "oval")

    def test_style_exchange_and_shortcuts(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        window.select("#14B8A6")
        window.set_emoji("⭐")
        window.set_ink("#FDE047")
        window.preference("sharp", True)
        with patch("src.ui.dashboard.favorites.simpledialog.askstring", return_value="Studio"):
            window.body.actions["save_style"][0]()
        window.navigate(1)
        with patch("src.ui.dashboard.favorites.simpledialog.askinteger", return_value=4):
            window.body.actions["bind_style0"][0]()
        saved = AppState()
        self.assertEqual(saved.style_keys, {"4": "Studio"})
        window.select("#EF4444")
        window.set_emoji("")
        window.style_shortcut("4")
        self.assertEqual(window.color, "#14B8A6")
        self.assertEqual(window.emoji, recolor("⭐", "#FDE047"))
        self.assertTrue(window.settings.sharp)
        path = self.root / "styles.json"
        saved.export_styles(path)
        self.assertEqual(set(json.loads(path.read_text())["styles"]), {"Studio"})
        imported = AppState(self.root / "imported.json")
        imported.import_styles(path)
        self.assertEqual(imported.styles, saved.styles)
        with self.assertRaises(ValueError):
            imported.import_styles(path)
        self.assertFalse(imported.style_keys)

    def test_batch_review_and_selective_restore(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        paths = [self.root / name for name in ("First", "Second")]
        for path in paths:
            path.mkdir()
            self.assertTrue(FolderManager.apply_color(str(path), "#EF4444").success)
            window._set_folder(str(path))
        window.body.actions["review_batch"][0]()
        self.assertIn("#EF4444", window.results[paths[0]][0])
        self.assertEqual(FolderManager.current_style(paths[0]), ["#EF4444", ""])
        window.run("restore", {paths[0]: window.folders[paths[0]]})
        deadline = time.monotonic()+5
        while window.busy and time.monotonic() < deadline:
            window.update()
            time.sleep(.01)
        self.assertFalse(window.busy)
        self.assertFalse(list(paths[0].iterdir()))
        self.assertEqual(FolderManager.current_style(paths[1]), ["#EF4444", ""])
        self.assertTrue(FolderManager.restore_folder(str(paths[1])).success)

    def test_home_actions(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        window.preference("language", "es")
        self.assertEqual(window.title(), "Carpet Color")
        self.assertFalse(window.body.find_withtag("preview"))
        self.assertFalse({"sizes", "browse"} & window.body.actions.keys())
        for index in range(36):
            items = window.body.find_withtag(f"color{index}")
            x1, y1, x2, y2 = window.body.bbox(items[0])
            self.assertAlmostEqual(x2-x1, y2-y1, delta=1)
            self.assertLess(window.body.bbox(items[1])[3], y1)
        folder = self.root / "Studio"
        folder.mkdir()
        with patch("src.ui.dashboard.home.filedialog.askdirectory", return_value=str(folder)):
            window.body.actions["drop"][0]()
        deadline = time.monotonic()+5
        while not window.body.find_withtag("preview") and time.monotonic() < deadline:
            window.update()
            time.sleep(.01)
        self.assertEqual(len(window.body.find_withtag("preview")), 1)
        window.navigate(3)
        window.nav.actions["home"][0]()
        self.assertEqual(window.page, 0)
        window.remove(folder)
        self.assertFalse(window.body.find_withtag("preview"))

    def test_image_center_ignores_transparent_padding(self):
        padded = Image.new("RGBA", (400, 300))
        padded.paste("#FF00FF", (10, 20, 110, 70))
        path = self.root / "offset.png"
        padded.save(path)
        mark = import_symbol(path)
        preview = FolderIconGenerator.preview("#3B82F6", mark)
        base = FolderIconGenerator.preview("#3B82F6")
        x1, y1, x2, y2 = ImageChops.difference(preview.convert("RGB"), base.convert("RGB")).getbbox()
        self.assertAlmostEqual((x1+x2)/2, 128, delta=1)
        self.assertAlmostEqual((y1+y2)/2, 142, delta=1)
        self.assertGreater(x2-x1, 110)
        path = self.root / "photo.jpg"
        padded.convert("RGB").save(path)
        self.assertTrue(import_symbol(path))
        path = self.root / "unsupported.bmp"
        padded.save(path)
        with self.assertRaises(OSError):
            import_symbol(path)

    def test_confirmed_upgrade_launches_interactive_setup(self):
        window = MainWindow()
        window.installed = True
        window.installer = self.root / updates.INSTALLER
        window.installer.write_bytes(b"test installer")
        window.release = updates.Release("v3.0.0", "", "", digest=updates.hash_file(window.installer))
        with patch.object(updates, "signature", return_value="NotSigned"), \
                patch("src.ui.dashboard.update_panel.messagebox.askyesno", return_value=True), \
                patch("src.ui.dashboard.update_panel.subprocess.Popen") as launch:
            window.open_installer()
            deadline = time.monotonic()+5
            while window.update_task and time.monotonic() < deadline:
                window.update()
                time.sleep(.01)
            launch.assert_called_once_with([str(window.installer), "/CCUpdate=1",
                                           f"/DIR={Path(sys.executable).parent}"], cwd=self.root)
            self.assertEqual(json.loads(window.update_receipt.read_text())["target"], "v3.0.0")

    def test_release_metadata_download_and_cancellation(self):
        content = b"test bytes"
        tag = "v3.0.0"
        url = f"https://github.com/{updates.PROJECT}/releases/download/{tag}/{updates.INSTALLER}"
        asset = dict(name=updates.INSTALLER, browser_download_url=url, size=len(content),
                     digest="sha256:"+hashlib.sha256(content).hexdigest())
        data = dict(draft=False, prerelease=False, tag_name=tag, published_at="2026-12-31T12:00:00Z",
                    assets=[asset])
        release = updates.parse(data)
        self.assertTrue(release.newer)
        self.assertFalse(updates.parse({**data, "tag_name": "v2.1.0"}).newer)
        for bad in ({"draft": True}, {"prerelease": True}, {"tag_name": "v3.0.0-beta"},
                    {"assets": [{**asset, "browser_download_url": "https://example.org/setup.exe"}]}):
            with self.assertRaises(ValueError):
                updates.parse({**data, **bad})
        cancel = threading.Event()
        with patch.object(updates, "request", side_effect=lambda url: io.BytesIO(content)):
            path = updates.download(release, cancel)
            self.addCleanup(path.parent.rmdir)
            self.addCleanup(path.unlink)
            self.assertEqual(updates.hash_file(path), release.digest)
            with self.assertRaises(ValueError):
                updates.download(updates.parse({**data, "assets": [{**asset, "digest": "sha256:"+"0"*64}]}), cancel)
            cancel.set()
            with self.assertRaises(InterruptedError):
                updates.download(release, cancel)
        with patch.object(updates, "request", side_effect=OSError("offline")):
            with self.assertRaises(OSError):
                updates.check()
        manifest = dict(name="SHA256SUMS", browser_download_url=url.rsplit("/", 1)[0]+"/SHA256SUMS")
        metadata = {**data, "assets": [{**asset, "digest": None}, manifest]}
        line = f"{release.digest}  {updates.INSTALLER}\r\n".encode()
        with patch.object(updates, "request", return_value=io.BytesIO(line)):
            self.assertEqual(updates.parse(metadata), release)
        with patch.object(updates, "request", return_value=io.BytesIO(line*2)):
            with self.assertRaises(ValueError):
                updates.parse(metadata)

    @unittest.skipUnless(sys.platform == "win32", "Requires Windows Authenticode")
    def test_windows_signature_inspection(self):
        sample = self.root / updates.INSTALLER
        sample.write_bytes(b"invalid executable")
        with self.assertRaises(ValueError):
            updates.signature(sample)
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        self.assertEqual(updates.signature(shell), "Valid")

    def test_installer_consent_and_tampering(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.installed = True
        window.installer = self.root / updates.INSTALLER
        content = b"test installer"
        window.release = updates.Release("v3.0.0", "", "", digest=hashlib.sha256(content).hexdigest())

        def alter_after_prompt(*args, **kwargs):
            window.installer.write_bytes(b"modified")
            return True

        with patch.object(updates, "signature", return_value="NotSigned"), \
                patch("src.ui.dashboard.update_panel.messagebox.askyesno") as confirm, \
                patch("src.ui.dashboard.update_panel.subprocess.Popen") as launch:
            for decision in (lambda *args, **kwargs: False, alter_after_prompt):
                window.installer.write_bytes(content)
                confirm.side_effect = decision
                window.open_installer()
                deadline = time.monotonic()+5
                while window.update_task and time.monotonic() < deadline:
                    window.update()
                    time.sleep(.01)
                self.assertIsNone(window.update_task)
            self.assertEqual(confirm.call_count, 2)
            launch.assert_not_called()
            self.assertFalse(window.update_receipt.exists())
        with self.assertRaises(ValueError):
            updates.verify_installer(window.installer, window.release)

    def test_periodic_check_is_opt_in(self):
        window = MainWindow()
        self.addCleanup(window.close)
        with patch.object(window, "check_release") as check, patch.object(window, "after") as schedule:
            window.periodic_update()
            check.assert_not_called()
            schedule.assert_not_called()
            window.settings.check_updates = True
            window.periodic_update()
            check.assert_called_once()
            schedule.assert_called_once_with(21600000, window.periodic_update)
            window.periodic_job = None

    def test_appearance_settings_and_diagnostic(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        window.preference("language", "es")
        window.nav.actions["nav3"][0]()
        self.assertEqual(window.heading, "Personalización")
        window.body.actions["preset1"][0]()
        window.body.actions["compact"][0]()
        window.body.actions["save"][0]()
        self.assertEqual(appearance.load(window.theme_path), window.saved_theme)
        window.navigate(3)
        for name in ("enable_drag_drop", "remember_history", "reduced_motion", "menu", "startup"):
            window.body.focus_item(name)
            self.assertTrue(window.tooltip)
        window.body.actions["remember_history"][0]()
        self.assertFalse(window.settings.remember_history)
        window.navigate(4)
        with patch.object(window, "clipboard_clear"), patch.object(window, "clipboard_append") as copy:
            window.diagnostic()
            diagnostic = copy.call_args.args[0]
        self.assertNotIn(str(self.root), diagnostic)
        self.assertEqual(json.loads(diagnostic)["version"], __version__)
        window.navigate(0)
        self.assertEqual(window.color, "#3B82F6")
        self.assertEqual(window.emoji, "")

    def test_optional_integrations_and_batch_summary(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.update()
        window.navigate(3)
        with patch("src.ui.dashboard.settings.messagebox.askyesno", return_value=False), \
                patch("src.ui.dashboard.settings.menu.configure") as configure, \
                patch("src.ui.dashboard.settings.integration.set_startup") as startup:
            window.preference("menu", True)
            window.preference("startup", True)
            configure.assert_not_called()
            startup.assert_not_called()
        window.body.focus_item("enable_drag_drop")
        window.body.invoke(None)
        self.assertFalse(window.settings.enable_drag_drop)
        window.navigate(0)
        folder = self.root / "Studio"
        folder.mkdir()
        window._set_folder(str(folder))
        window.run("restore")
        end = time.monotonic()+5
        while window.busy and time.monotonic() < end:
            window.update()
            time.sleep(.01)
        self.assertFalse(window.busy)
        self.assertIn("1 skipped", window.status)
        self.assertFalse(list(folder.iterdir()))
