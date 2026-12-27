from __future__ import annotations

import base64
import ctypes
import hashlib
import json
import os
import re
import stat
import tempfile
import uuid
from contextlib import contextmanager
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from src.core.icon_generator import FolderIconGenerator


STATE_DIR = ".carpet-color-state"
STATE_FORMAT = "Carpet Color folder state v1"
INI = "desktop.ini"
MAX_INI_BYTES = 1024 * 1024
READONLY, HIDDEN, SYSTEM = 1, 2, 4
SETTABLE = READONLY | HIDDEN | SYSTEM | 32 | 128 | 256 | 4096 | 8192
ICON_NAME = re.compile(r"icon-[0-9a-f]{32}\.ico")
SHELL_SECTION = re.compile(r"^\s*\[\.ShellClassInfo\]\s*$", re.IGNORECASE)
ICON_KEY = re.compile(r"^\s*(?:IconResource|IconFile|IconIndex)\s*=", re.IGNORECASE)


@dataclass(frozen=True)
class FolderColorResult:
    success: bool
    message: str
    folder_path: Path | None = None
    icon_path: Path | None = None
    error: str | None = None


class FolderManager:
    @staticmethod
    def apply_color(folder_path: str, hex_color: str, scale_percent: int = 100) -> FolderColorResult:
        def render(path):
            FolderIconGenerator.generate(hex_color, path, scale_percent=scale_percent)

        return FolderManager._change(folder_path, render)

    @staticmethod
    def restore_folder(folder_path: str) -> FolderColorResult:
        return FolderManager._change(folder_path, None)

    @staticmethod
    def _change(folder_path, render):
        restoring = render is None
        action = "restore the folder" if restoring else "apply the icon"
        try:
            folder = FolderManager._validate_folder(folder_path)
            with _folder_lock(folder):
                icon_path, changed = _change_folder(folder, render)
            if changed:
                _notify_explorer(folder)
            message = "Folder restored." if restoring else "Color applied."
            if not changed:
                message = "This folder has no changes recorded by Carpet Color."
            return FolderColorResult(True, message, folder, icon_path)
        except (OSError, ValueError, RuntimeError) as exc:
            return FolderColorResult(False, f"Could not {action}.", error=str(exc))

    @staticmethod
    def _validate_folder(folder_path: str) -> Path:
        if not folder_path.strip():
            raise ValueError("Select a folder first.")
        target = Path(folder_path).expanduser()
        info = target.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Select a regular Windows folder.")
        return target.resolve(strict=True)


@contextmanager
def _folder_lock(folder):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateMutexW
    create.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    create.restype = wintypes.HANDLE
    wait = kernel.WaitForSingleObject
    wait.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    wait.restype = wintypes.DWORD
    kernel.ReleaseMutex.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    identity = hashlib.sha256(os.path.normcase(str(folder)).encode("utf-8")).hexdigest()
    mutex = create(None, False, f"Local\\CarpetColor-{identity}")
    if not mutex:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        result = wait(mutex, 5000)
        if result not in (0, 0x80):
            raise OSError("The folder is busy. Try again in a moment.")
        try:
            yield
        finally:
            kernel.ReleaseMutex(mutex)
    finally:
        kernel.CloseHandle(mutex)


def _change_folder(folder, render):
    journal = folder / STATE_DIR
    ini = folder / INI
    manifest = journal / "state.json"
    pending_path = journal / "pending.json"

    before = _snapshot(ini)
    initial_attrs = _attrs(folder)
    if journal.exists() or journal.is_symlink():
        if not journal.is_dir() or _attrs(journal) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError("The reserved Carpet Color path belongs to another file or folder.")
        previous = _load_state(manifest)
        _recover(folder, journal, previous, pending_path)
        before = _snapshot(ini)
        initial_attrs = _attrs(folder)
        previous = _load_state(manifest)
        if previous["active"] and _content(before) != _content(previous["installed"]):
            raise OSError("desktop.ini was changed outside Carpet Color. Its current settings were preserved.")
    else:
        if render is None:
            return None, False
        previous = {"format": STATE_FORMAT, "revision": "", "active": None,
                    "original": before, "folder_attrs": initial_attrs}
        journal.mkdir()
        try:
            _set_attrs(journal, _attrs(journal) | HIDDEN)
            _write_json(manifest, previous)
        except OSError:
            journal.rmdir()
            raise

    if render is None and not previous["active"]:
        _dispose_if_empty(journal, manifest)
        return None, False

    revision = uuid.uuid4().hex
    icon_name = f"icon-{revision}.ico" if render is not None else None
    icon_path = journal / icon_name if icon_name else None
    pending = {
        "format": STATE_FORMAT, "revision": revision, "before": before,
        "folder_attrs": initial_attrs, "new_icon": icon_name, "old_icon": previous["active"],
    }
    _write_json(pending_path, pending)
    try:
        if render is None:
            desired = previous["original"]
            # Restore only the flag owned by the app and preserve unrelated current flags.
            desired_attrs = (initial_attrs & ~READONLY) | (previous["folder_attrs"] & READONLY)
        else:
            render(icon_path)
            _set_attrs(icon_path, _attrs(icon_path) | HIDDEN | SYSTEM)
            resource = f".\\{STATE_DIR}\\{icon_name},0"
            overlay = _overlay(before, resource)
            if len(overlay) > MAX_INI_BYTES:
                raise OSError("The new desktop.ini would be too large to customize safely.")
            desired = {
                "bytes": _encode(overlay),
                "attrs": (_flags(before) | HIDDEN | SYSTEM) & ~READONLY,
            }
            desired_attrs = initial_attrs | READONLY
        if _content(_snapshot(ini)) != _content(before):
            raise OSError("desktop.ini changed during the operation. Its current contents were preserved.")
        pending["after"] = desired
        _write_json(pending_path, pending)
        _restore_ini(ini, desired)
        _set_attrs(folder, desired_attrs)
        current = dict(previous, revision=revision, active=icon_name, installed=desired)
        _write_json(manifest, current)
    except (OSError, ValueError, RuntimeError) as exc:
        try:
            _recover(folder, journal, previous, pending_path)
            if not previous["active"]:
                _dispose_if_empty(journal, manifest)
        except (OSError, ValueError) as rollback_error:
            raise OSError(f"{exc} Automatic recovery is pending: {rollback_error}") from exc
        raise

    # A cleanup failure leaves the committed journal available for the next operation.
    try:
        _recover(folder, journal, current, pending_path)
        if render is None:
            _dispose_if_empty(journal, manifest)
    except OSError:
        pass
    return icon_path, True


def _recover(folder, journal, state, pending_path):
    if not pending_path.exists():
        return
    pending = _load_state(pending_path, pending=True)
    committed = pending["revision"] == state["revision"]
    if not committed and "after" in pending:
        current = _snapshot(folder / INI)
        expected = (_content(pending["before"]), _content(pending["after"]))
        if _content(current) not in expected:
            raise OSError("desktop.ini changed during recovery. Its current contents were preserved.")
        _restore_ini(folder / INI, pending["before"])
        _set_attrs(folder, pending["folder_attrs"])
    stale = pending["old_icon"] if committed else pending["new_icon"]
    if stale:
        _unlink_owned(journal / stale)
    _unlink_owned(pending_path)


def _dispose_if_empty(journal, manifest):
    if set(journal.iterdir()) == {manifest}:
        state = _load_state(manifest)
        _unlink_owned(manifest)
        try:
            journal.rmdir()
        except OSError:
            _write_json(manifest, state)
            raise


def _load_state(path, *, pending=False):
    try:
        snapshot = _snapshot(path)
        state = json.loads(_content(snapshot))
        if state["format"] != STATE_FORMAT or not isinstance(state["revision"], str):
            raise ValueError
        icon_fields = ("new_icon", "old_icon") if pending else ("active",)
        for field in icon_fields:
            value = state[field]
            if value is not None and not ICON_NAME.fullmatch(value):
                raise ValueError
        for field in (("before", "after") if pending else ("original", "installed")):
            if field == "after" and field not in state:
                continue
            if field == "installed" and not state["active"]:
                continue
            saved = state[field]
            if saved is not None:
                _content(saved)
                if type(saved["attrs"]) is not int:
                    raise ValueError
        if type(state["folder_attrs"]) is not int:
            raise ValueError
        return state
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise OSError(f"Carpet Color could not safely read {path.name}. Existing files were preserved.") from exc


def _snapshot(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise OSError(f"{path.name} must be a regular file without links.")
    limit = MAX_INI_BYTES if path.name.lower() == INI else 4 * MAX_INI_BYTES
    if info.st_size > limit:
        raise OSError(f"{path.name} is too large to customize safely.")
    return {"bytes": _encode(path.read_bytes()), "attrs": info.st_file_attributes,
            "atime": info.st_atime_ns, "mtime": info.st_mtime_ns}


def _encode(data):
    return base64.b64encode(data).decode("ascii")


def _content(snapshot):
    return base64.b64decode(snapshot["bytes"], validate=True) if snapshot is not None else None


def _flags(snapshot):
    return snapshot["attrs"] if snapshot is not None else 0


def _overlay(snapshot, resource):
    raw = _content(snapshot) or b""
    if raw.startswith(b"\xff\xfe"):
        text = raw.decode("utf-16")
    elif raw.startswith(b"\xfe\xff"):
        text = raw.decode("utf-16")
    elif b"\x00" in raw:
        text = raw.decode("utf-16-le")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("mbcs")
    output = []
    replaced = False
    in_section = False
    for line in text.splitlines():
        if line.lstrip().startswith("["):
            in_section = bool(SHELL_SECTION.fullmatch(line))
        if in_section and ICON_KEY.match(line):
            continue
        output.append(line)
        if in_section and not replaced:
            output.append(f"IconResource={resource}")
            replaced = True
    if not replaced:
        output.extend(("[.ShellClassInfo]", f"IconResource={resource}"))
    return ("\r\n".join(output) + "\r\n").encode("utf-16")


def _restore_ini(path, snapshot):
    current = _snapshot(path)
    if snapshot is None:
        if current is not None:
            _unlink_owned(path)
        return
    if _content(snapshot) != _content(current):
        _atomic_write(path, _content(snapshot))
    if "mtime" in snapshot and (
        current is None or _content(snapshot) != _content(current)
        or snapshot["mtime"] != current["mtime"] or snapshot["atime"] != current["atime"]
    ):
        _set_attrs(path, _attrs(path) & ~READONLY)
        os.utime(path, ns=(snapshot["atime"], snapshot["mtime"]))
    _set_attrs(path, snapshot["attrs"])


def _write_json(path, data):
    _atomic_write(path, json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def _atomic_write(path, data):
    fd, temporary = tempfile.mkstemp(prefix=".carpet-color-", dir=path.parent)
    temp = Path(temporary)
    prior = None
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists():
            prior = _attrs(path)
            _set_attrs(path, prior & ~(READONLY | HIDDEN | SYSTEM))
        if prior is not None and path.name.lower() == INI:
            # ReplaceFile preserves the original file's NTFS metadata and named streams.
            replace = ctypes.WinDLL("kernel32", use_last_error=True).ReplaceFileW
            replace.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                wintypes.DWORD, wintypes.LPVOID, wintypes.LPVOID)
            replace.restype = wintypes.BOOL
            if not replace(str(path), str(temp), None, 0, None, None):
                raise ctypes.WinError(ctypes.get_last_error())
        else:
            os.replace(temp, path)
    except OSError:
        if prior is not None and path.exists():
            _set_attrs(path, prior)
        raise
    finally:
        temp.unlink(missing_ok=True)


def _unlink_owned(path):
    if path.exists():
        prior = _attrs(path)
        _set_attrs(path, prior & ~(READONLY | HIDDEN | SYSTEM))
        try:
            path.unlink()
        except OSError:
            _set_attrs(path, prior)
            raise


def _attrs(path):
    return path.lstat().st_file_attributes


def _set_attrs(path, value):
    actual = _attrs(path)
    if (actual & SETTABLE) == (value & SETTABLE):
        return
    attrs = value & SETTABLE & ~128
    setter = ctypes.WinDLL("kernel32", use_last_error=True).SetFileAttributesW
    setter.argtypes = (wintypes.LPCWSTR, wintypes.DWORD)
    setter.restype = wintypes.BOOL
    if not setter(str(path), attrs or 128):
        raise ctypes.WinError(ctypes.get_last_error())


def _notify_explorer(folder):
    notify = ctypes.windll.shell32.SHChangeNotify
    notify.argtypes = (wintypes.LONG, wintypes.UINT, wintypes.LPCWSTR, wintypes.LPCWSTR)
    notify.restype = None
    notify(0x00002000, 0x1005, str(folder), None)  # SHCNE_UPDATEITEM
    notify(0x00001000, 0x1005, str(folder.parent), None)  # SHCNE_UPDATEDIR
