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
from contextlib import ExitStack, contextmanager
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from src.core.icon_generator import FolderIconGenerator, normalize_hex_color
from src.core.symbols import PREFIX, validate_symbol
from src.core.app_state import AppState
from src.core import shell
from src.core.windows_files import (
    ARCHIVE, GENERIC_READ, GENERIC_WRITE, HIDDEN, READONLY, SHARE_READ, SHARE_WRITE, SYSTEM, WRITE_ATTRIBUTES,
    checked_handle, identity, rename_owned, set_handle_attrs, unlink_owned as _unlink_owned, validate,
)


STATE_DIR = ".carpet-color-state"
STATE_FORMAT = "Carpet Color folder state v2"
INI = "desktop.ini"
MAX_INI_BYTES = 1024 * 1024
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
    undo: Undo | None = None


@dataclass(frozen=True)
class Undo:
    folder: Path
    folder_id: tuple
    revision: str | None
    previous: tuple | None
    original: dict | None
    attrs: int
    installed: dict | None


class FolderManager:
    @staticmethod
    def apply_color(folder_path: str, hex_color: str, scale_percent: int = 100, *,
                    emoji="", expected=None, sharp=False) -> FolderColorResult:
        def render(path):
            FolderIconGenerator.generate(hex_color, path, scale_percent=scale_percent, emoji=emoji, sharp=sharp)

        return FolderManager._change(folder_path, render, (hex_color, emoji, sharp), expected=expected)

    @staticmethod
    def undo(change: Undo):
        render = None
        if change.previous:
            color, emoji, sharp = change.previous
            render = lambda path: FolderIconGenerator.generate(color, path, emoji=emoji, sharp=sharp)
        return FolderManager._change(str(change.folder), render, change.previous, change)

    @staticmethod
    def rename(folder_path, name, expected):
        folder = FolderManager._validate_folder(folder_path)
        if (not name or name.endswith((" ", ".")) or len(name.encode("utf-16-le")) > 510
                or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                or re.fullmatch(r"(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[0-9¹²³]|LPT[0-9¹²³])",
                                name.split(".")[0].rstrip(), re.I)):
            raise ValueError("Invalid Windows folder name.")
        destination = folder.with_name(name)
        _reject_protected(destination)
        with _folder_lock(folder), ExitStack() as guards:
            for parent in reversed(folder.parents):
                if parent != Path(parent.anchor):
                    guards.enter_context(checked_handle(parent, share=SHARE_READ | SHARE_WRITE, directory=True))
            validate(folder.lstat(), folder, expected, directory=True)
            if destination.exists():
                raise FileExistsError("The destination already exists.")
            rename_owned(folder, destination, expected, directory=True)
        ctypes.windll.shell32.SHChangeNotify(0x20000, 0x1005, str(folder), str(destination))
        shell.notify(destination)
        return destination

    @staticmethod
    def restore_folder(folder_path: str, *, expected=None) -> FolderColorResult:
        return FolderManager._change(folder_path, None, expected=expected)

    @staticmethod
    def _change(folder_path, render, style=None, undo=None, *, expected=None):
        restoring = render is None
        action = "restore the folder" if restoring else "apply the icon"
        try:
            folder = FolderManager._validate_folder(folder_path)
            with _folder_lock(folder), ExitStack() as guards:
                for element in (*reversed(folder.parents), folder):
                    if element != Path(element.anchor):
                        guards.enter_context(checked_handle(element, expected if element == folder else None,
                                                            share=SHARE_READ | SHARE_WRITE, directory=True))
                if style:
                    style = (normalize_hex_color(style[0]), style[1], bool(len(style) > 2 and style[2]))
                icon_path, changed, command = _change_folder(folder, render, style, undo)
            if changed:
                shell.notify(folder)
            message = "Folder restored." if restoring else "Color applied."
            if not changed:
                message = "This folder has no changes recorded by Carpet Color."
            return FolderColorResult(True, message, folder, icon_path, undo=command)
        except (OSError, ValueError, RuntimeError) as exc:
            return FolderColorResult(False, f"Could not {action}.", error=str(exc))

    @staticmethod
    def current_style(folder):
        folder = FolderManager._validate_folder(str(folder))
        journal = _journal(folder)
        if not os.path.lexists(journal):
            return None
        for parent in (journal.parent.parent, journal.parent):
            validate(parent.lstat(), parent, directory=True)
        journal_id = identity(validate(journal.lstat(), journal, directory=True))
        state, _ = _load_state(journal / "state.json", journal_id)
        if state.get("folder") != identity(folder.lstat()):
            raise OSError("The recovery record is for a different folder.")
        if state["active"]:
            current = _snapshot(folder / INI)
            if current is None and state["original"] is None:
                return None
            _check_snapshot(folder / INI, current, state["installed"])
            _check_icon(folder, state["active"])
            if not _attrs(folder) & READONLY:
                raise OSError("Folder attributes changed outside Carpet Color.")
            return _style(state)[:2]
        return None

    @staticmethod
    def _validate_folder(folder_path: str) -> Path:
        if not folder_path.strip() or not Path(folder_path).is_absolute():
            raise ValueError("Select a folder first.")
        target = Path(os.path.abspath(folder_path))
        _reject_protected(target)
        for element in (*reversed(target.parents), target):
            if element != Path(element.anchor):
                validate(element.lstat(), element, directory=True)
        resolved = target.resolve(strict=True)
        _reject_protected(resolved)
        return resolved


def _reject_protected(target):
    root = Path(target.anchor)
    if target == root or str(target).casefold().startswith(("\\\\.\\", "\\\\?\\globalroot\\")):
        raise ValueError("Select a folder below the volume root.")
    fixed_names = ("Windows", "Program Files", "Program Files (x86)", "ProgramData",
                   "System Volume Information", "$Recycle.Bin", "Recovery", "Boot", "EFI",
                   "WindowsApps", "WpSystem", "MSOCache", "Config.Msi", "Windows.old", "PerfLogs",
                   "Users/Default", "Users/Default User", "Users/All Users")
    protected = [root / name for name in fixed_names]
    for variable in ("SystemRoot", "windir", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData"):
        path = os.environ.get(variable)
        if path and Path(path).is_absolute():
            protected.append(Path(path))
    protected.append(AppState.default_state_path().parent)
    if target == Path.home() or target == root / "Users":
        raise ValueError("The user profile is protected.")
    if any(target.is_relative_to(path) for path in protected):
        raise ValueError("Windows system folders and their descendants are protected.")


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
    key = hashlib.sha256(str(identity(folder.lstat())).encode("utf-8")).hexdigest()
    mutex = create(None, False, f"Local\\CarpetColor-{key}")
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


def _style(state):
    """Read custom thumbnails while keeping the 2.1 recovery format usable."""
    style = state.get("style")
    if style:
        return [style[0], state.get("custom_symbol", style[1]), state.get("sharp", False)]
    return None


def _journal(folder):
    volume, inode = identity(folder.lstat())
    return AppState.default_state_path().parent / "recovery" / f"{volume:x}-{inode:x}"


def _change_folder(folder, render, style, undo):
    legacy = folder / STATE_DIR
    journal = _journal(folder)
    if undo and tuple(identity(folder.lstat())) != undo.folder_id:
        raise OSError("The folder was replaced.")
    if os.path.lexists(legacy):
        if os.path.lexists(journal) or undo:
            raise OSError("Conflicting recovery records.")
        journal = legacy
    else:
        for parent in (journal.parent.parent, journal.parent):
            if not os.path.lexists(parent):
                if render is None and not undo:
                    return None, False, None
                parent.mkdir(exist_ok=True)
            validate(parent.lstat(), parent, directory=True)
    created = False
    try:
        journal_id = identity(validate(journal.lstat(), journal, directory=True))
    except FileNotFoundError:
        if render is None:
            if undo:
                raise OSError("The folder was changed after this action.")
            return None, False, None
        journal.mkdir()
        journal_id = identity(validate(journal.lstat(), journal, directory=True))
        created = True

    try:
        with checked_handle(journal, journal_id, share=SHARE_READ | SHARE_WRITE, directory=True):
            result, inactive = _change_managed(folder, journal, journal_id, render, created, style, undo)
    except (OSError, ValueError, RuntimeError):
        if created:
            _dispose_if_empty(journal, journal_id)
        raise
    if inactive:
        _dispose_if_empty(journal, journal_id)
    return result


def _change_managed(folder, journal, journal_id, render, created, style, undo):
    ini = folder / INI
    manifest = journal / "state.json"
    pending_path = journal / "pending.json"
    if created:
        _set_attrs(journal, _attrs(journal) | HIDDEN)
        previous = {"format": STATE_FORMAT, "journal": journal_id, "revision": "", "active": None,
                    "folder": identity(folder.lstat()),
                    "original": _snapshot(ini), "folder_attrs": _attrs(folder)}
        _write_json(manifest, previous, expected=None)
        manifest_snapshot = _snapshot(manifest)
    else:
        previous, manifest_snapshot = _load_state(manifest, journal_id)
        if journal.parent != folder and previous.get("folder") != identity(folder.lstat()):
            raise OSError("The recovery record is for a different folder.")
        _recover(folder, journal, previous, pending_path)

    before = _snapshot(ini)
    initial_attrs = _attrs(folder)
    if undo:
        if (undo.revision != (previous["revision"] if previous["active"] else None)
                or initial_attrs != undo.attrs or not _same_snapshot(before, undo.installed)):
            raise OSError("The folder was changed after this action.")
        if not previous["active"] and not created:
            raise OSError("Recovery is incomplete.")
    if undo and created:
        previous["original"] = undo.original
    if previous["active"]:
        if before is not None or render is not None or previous["original"] is not None or undo:
            _check_snapshot(ini, before, previous["installed"])
        if not initial_attrs & READONLY:
            raise OSError("Folder attributes changed outside Carpet Color.")
        _check_icon(journal if journal.parent == folder else folder, previous["active"])
    if render is None and not previous["active"]:
        return (None, False, None), True

    revision = uuid.uuid4().hex
    location = journal if journal.parent == folder else folder
    icon_path = location / f"icon-{revision}.ico" if render is not None else None
    transfer = location / f"ini-{revision}.tmp"
    pending = {"format": STATE_FORMAT, "journal": journal_id, "revision": revision,
               "before": before, "folder_attrs": initial_attrs, "new_icon": None, "old_icon": previous["active"]}
    _write_json(pending_path, pending, expected=None)
    try:
        if render is None:
            desired = previous["original"]
            desired_attrs = (initial_attrs & ~READONLY) | (previous["folder_attrs"] & READONLY)
            mode = "edit" if desired is not None else "remove" if before is not None else "missing"
        else:
            with icon_path.open("xb"):
                pass
            icon_id = identity(validate(icon_path.lstat(), icon_path))
            pending["new_icon"] = {"name": icon_path.name, "id": icon_id}
            _update_pending(pending_path, pending)
            with checked_handle(icon_path, icon_id, share=SHARE_READ | SHARE_WRITE):
                render(icon_path)
            _set_attrs(icon_path, _attrs(icon_path) | HIDDEN | SYSTEM, expected=icon_id)
            pending["new_icon"]["snapshot"] = _icon_digest(icon_path)
            overlay = _overlay(before, f".\\{icon_path.relative_to(folder)},0")
            if len(overlay) > MAX_INI_BYTES:
                raise OSError("The new desktop.ini would be too large to customize safely.")
            desired = {"bytes": _encode(overlay), "attrs": (_flags(before) | HIDDEN | SYSTEM) & ~(READONLY | 128)}
            desired_attrs = initial_attrs | READONLY
            mode = "edit" if before is not None else "create"

        _check_snapshot(ini, _snapshot(ini), before)
        if _attrs(folder) != initial_attrs:
            raise OSError("Folder attributes changed during the operation. The current attributes were preserved.")
        if mode == "create":
            with transfer.open("xb") as stream:
                stream.write(_content(desired))
                stream.flush()
                os.fsync(stream.fileno())
            transfer_id = identity(validate(transfer.lstat(), transfer))
            pending["transfer"] = transfer_id
            _update_pending(pending_path, pending)
            _set_attrs(transfer, desired["attrs"] | ARCHIVE, expected=transfer_id)
            desired = _snapshot(transfer)

        pending.update(after=desired, mode=mode, readonly=bool(desired_attrs & READONLY))
        _update_pending(pending_path, pending)
        if mode == "create":
            rename_owned(transfer, ini, pending["transfer"])
        elif mode == "remove":
            rename_owned(ini, transfer, before["id"])
        elif mode == "edit":
            _restore_ini(ini, desired, before)
        old_readonly = bool(initial_attrs & READONLY)
        _set_folder_readonly(folder, old_readonly, pending["readonly"])
        if old_readonly != pending["readonly"]:
            pending["folder_changed"] = True
            try:
                _update_pending(pending_path, pending)
            except OSError:
                _set_folder_readonly(folder, pending["readonly"], old_readonly)
                raise
        installed = _snapshot(ini)
        if icon_path is not None:
            _check_snapshot(ini, installed, dict(desired, id=installed["id"]))
            installed = _confirm_icon(folder, icon_path, installed, desired_attrs)
        current = dict(previous, revision=revision, active=pending["new_icon"], installed=installed,
                       retired=previous["active"], removed_ini=before["id"] if mode == "remove" else None)
        current.pop("custom_symbol", None)
        current.pop("sharp", None)
        if style and style[2]:
            current["sharp"] = True
        if style and style[1].startswith(PREFIX):
            current["custom_symbol"] = style[1]
            current["style"] = [style[0], ""]
        else:
            current["style"] = style[:2] if style else None
        _write_json(manifest, current, expected=manifest_snapshot)
    except (OSError, ValueError, RuntimeError) as exc:
        try:
            _recover(folder, journal, previous, pending_path)
        except (OSError, ValueError) as rollback_error:
            raise OSError(f"{exc} Automatic recovery is pending: {rollback_error}") from exc
        raise

    if previous["active"] and os.path.lexists(location / previous["active"]["name"]):
        _invalidate_icon(location / previous["active"]["name"])
    try:
        _recover(folder, journal, current, pending_path)
    except OSError:
        pass  # Keep the committed journal for a later cleanup attempt.
    command = None
    if (not undo and location == folder and (not previous["active"] or previous.get("style"))
            and (before or render)):
        command = Undo(folder, tuple(identity(folder.lstat())), revision if render else None,
                       _style(previous), previous["original"], _attrs(folder), current["installed"])
    return (icon_path, True, command), not current["active"]


def _confirm_icon(folder, icon_path, installed, desired_attrs):
    ini = folder / INI
    # Deny replacement while the Shell uses its path-based API. The journal
    # already contains the expected bytes and the original file identity.
    with checked_handle(ini, installed["id"], share=SHARE_READ | SHARE_WRITE):
        _check_snapshot(ini, _snapshot(ini), installed)
        try:
            shell.confirm_icon(folder, icon_path)
        finally:
            # Windows can clear SYSTEM on the folder and ARCHIVE on the INI.
            # Preserve only flags the native call is known to change.
            attrs = _attrs(folder)
            if (attrs ^ desired_attrs) == SYSTEM and desired_attrs & SYSTEM:
                _set_attrs(folder, desired_attrs, expected=identity(folder.lstat()))
        current = _snapshot(ini)
        if _attrs(folder) != desired_attrs:
            raise OSError("Folder attributes changed during Shell registration.")
        if current is None or (current["attrs"] ^ installed["attrs"]) & ~ARCHIVE:
            raise OSError("desktop.ini attributes changed during Shell registration.")
        _check_snapshot(ini, current, dict(installed, attrs=current["attrs"]))
        if current["attrs"] != installed["attrs"]:
            _set_attrs(ini, installed["attrs"], expected=installed["id"])
            current = _snapshot(ini)
            _check_snapshot(ini, current, installed)
        return current


def _icon_digest(path):
    snapshot = _snapshot(path)
    if snapshot is None:
        return None
    return hashlib.sha256(_content(snapshot)).hexdigest()


def _check_icon(journal, record):
    path = journal / record["name"]
    if "snapshot" in record and _icon_digest(path) != record["snapshot"]:
        raise OSError("The icon was changed outside Carpet Color.")
    try:
        validate(path.lstat(), path, record["id"])
    except FileNotFoundError:
        pass


def _update_pending(path, data):
    current, snapshot = _load_state(path, data["journal"], pending=True)
    if current["revision"] != data["revision"]:
        raise OSError("The transaction journal changed outside Carpet Color.")
    _write_json(path, data, expected=snapshot)


def _recover(folder, journal, state, pending_path):
    if _snapshot(pending_path) is None:
        return
    pending, pending_snapshot = _load_state(pending_path, state["journal"], pending=True)
    committed = pending["revision"] == state["revision"]
    before = pending["before"]
    if committed:
        removed_ini = before["id"] if pending.get("mode") == "remove" else None
        if (pending["old_icon"] != state.get("retired") or pending["new_icon"] != state["active"]
                or removed_ini != state.get("removed_ini")):
            raise OSError("The committed recovery journal no longer matches Carpet Color's records.")
    elif pending["old_icon"] != state["active"]:
        raise OSError("The recovery journal no longer matches Carpet Color's records.")
    ini = folder / INI
    location = journal if journal.parent == folder else folder
    transfer = location / f"ini-{pending['revision']}.tmp"
    if not committed and "after" in pending:
        current = _snapshot(ini)
        after = pending["after"]
        if not _same_snapshot(current, before):
            candidate = dict(after, id=before["id"]) if pending["mode"] == "edit" else after
            if (pending["new_icon"] and current is not None
                    and (current["attrs"] ^ candidate["attrs"]) == ARCHIVE):
                # The native API clears the archive bit after a successful write.
                candidate = dict(candidate, attrs=current["attrs"])
            _check_snapshot(ini, current, candidate)
            if pending["mode"] == "edit":
                _restore_ini(ini, before, current)
            elif pending["mode"] == "create":
                _unlink_owned(ini, after["id"])
            else:
                _check_snapshot(transfer, _snapshot(transfer), before)
                rename_owned(transfer, ini, before["id"])
        old_flag = bool(pending["folder_attrs"] & READONLY)
        if pending.get("folder_changed") and bool(_attrs(folder) & READONLY) == pending["readonly"]:
            _set_folder_readonly(folder, pending["readonly"], old_flag)
    if committed and pending.get("mode") == "remove":
        if os.path.lexists(transfer):
            _check_snapshot(transfer, _snapshot(transfer), before)
        _unlink_owned(transfer, before["id"])
    if pending.get("transfer"):
        _unlink_owned(transfer, pending["transfer"])
    stale = pending["old_icon"] if committed else pending["new_icon"]
    if stale:
        if "snapshot" in stale and os.path.lexists(location / stale["name"]):
            _check_icon(location, stale)
        _unlink_owned(location / stale["name"], stale["id"])
    _unlink_owned(pending_path, pending_snapshot["id"])


def _dispose_if_empty(journal, journal_id):
    manifest = journal / "state.json"
    try:
        with checked_handle(journal, journal_id, share=SHARE_READ | SHARE_WRITE, directory=True):
            entries = set(journal.iterdir())
            if entries == {manifest}:
                state, manifest_snapshot = _load_state(manifest, journal_id)
                if state["active"]:
                    return
                _unlink_owned(manifest, manifest_snapshot["id"])
            elif entries:
                return
        _unlink_owned(journal, journal_id, directory=True)
    except (OSError, ValueError):
        # Preserve a collision or any files left for recovery.
        return


def _valid_id(value):
    return (isinstance(value, list) and len(value) == 2
            and all(type(item) is int and item >= 0 for item in value) and value[1] > 0)


def _load_state(path, journal_id, *, pending=False):
    try:
        snapshot = _snapshot(path)
        state = json.loads(_content(snapshot))
        revision = state["revision"]
        if state["format"] != STATE_FORMAT or state["journal"] != journal_id:
            raise ValueError
        if not (not pending and revision == "" or re.fullmatch(r"[0-9a-f]{32}", revision)):
            raise ValueError
        icon_fields = ("new_icon", "old_icon") if pending else ("active",)
        for field in icon_fields:
            value = state[field]
            if value is not None and (not ICON_NAME.fullmatch(value["name"]) or not _valid_id(value["id"])):
                raise ValueError
            if value is not None and "snapshot" in value and not re.fullmatch(r"[0-9a-f]{64}", value["snapshot"]):
                raise ValueError
            if value is not None and field != "old_icon" and value["name"] != f"icon-{revision}.ico":
                raise ValueError
        for field in (("before", "after") if pending else ("original", "installed")):
            if (field == "after" and field not in state) or (field == "installed" and not state["active"]):
                continue
            saved = state[field]
            if saved is not None:
                _content(saved)
                if type(saved["attrs"]) is not int or ("id" in saved and not _valid_id(saved["id"])):
                    raise ValueError
                if field != "after" and not _valid_id(saved["id"]):
                    raise ValueError
        if not pending and state.get("style") is not None:
            if type(state.get("sharp", False)) is not bool:
                raise ValueError
            color, emoji = state["style"]
            validate_symbol(emoji)
            if "custom_symbol" in state:
                thumbnail = state["custom_symbol"]
                if emoji or not isinstance(thumbnail, str) or not thumbnail.startswith(PREFIX):
                    raise ValueError
                validate_symbol(thumbnail)
            if normalize_hex_color(color) != color:
                raise ValueError
        if type(state["folder_attrs"]) is not int:
            raise ValueError
        if pending and "transfer" in state and not _valid_id(state["transfer"]):
            raise ValueError
        if pending and "after" in state:
            if state["mode"] not in ("edit", "create", "remove", "missing") or type(state["readonly"]) is not bool:
                raise ValueError
            if state["mode"] == "create" and state["after"]["id"] != state["transfer"]:
                raise ValueError
            if state["mode"] in ("edit", "remove") and state["before"] is None:
                raise ValueError
        return state, snapshot
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise OSError(f"Carpet Color could not safely read {path.name}. Existing files were preserved.") from exc


def _snapshot(path):
    try:
        with checked_handle(path, access=GENERIC_READ) as descriptor:
            with os.fdopen(os.dup(descriptor), "rb") as stream:
                return _snapshot_stream(path, stream)
    except FileNotFoundError:
        return None


def _snapshot_stream(path, stream):
    info = os.fstat(stream.fileno())
    limit = MAX_INI_BYTES if path.name.lower() == INI else 4 * MAX_INI_BYTES
    if info.st_size > limit:
        raise OSError(f"{path.name} is too large to customize safely.")
    return {"bytes": _encode(stream.read(limit + 1)), "attrs": info.st_file_attributes, "id": identity(info),
            "atime": info.st_atime_ns, "mtime": info.st_mtime_ns}


def _same_snapshot(current, expected):
    if current is None or expected is None:
        return current is expected
    return all(current[key] == expected[key] for key in ("id", "attrs", "bytes"))


def _check_snapshot(path, current, expected):
    if not _same_snapshot(current, expected):
        raise OSError(f"{path.name} changed outside Carpet Color. The current file was preserved.")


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


def _restore_ini(path, snapshot, expected):
    if _same_snapshot(expected, dict(snapshot, id=expected["id"])):
        _check_snapshot(path, _snapshot(path), expected)
        return
    file_id = expected["id"]
    with checked_handle(path, file_id, access=WRITE_ATTRIBUTES, share=SHARE_READ | SHARE_WRITE) as guard:
        _check_snapshot(path, _snapshot(path), expected)
        writable = expected["attrs"] & ~READONLY
        set_handle_attrs(guard, writable)
        try:
            with checked_handle(path, file_id, access=GENERIC_READ | GENERIC_WRITE | WRITE_ATTRIBUTES) as descriptor:
                with os.fdopen(os.dup(descriptor), "r+b") as stream:
                    current = _snapshot_stream(path, stream)
                    adjusted = writable or 128
                    _check_snapshot(path, current, dict(expected, attrs=adjusted))
                    try:
                        if expected["bytes"] == snapshot["bytes"]:
                            set_handle_attrs(stream.fileno(), snapshot["attrs"], atime=snapshot.get("atime"),
                                             mtime=snapshot.get("mtime"))
                        else:
                            _write_ini_bytes(stream, snapshot)
                            if (os.fstat(descriptor).st_file_attributes ^ adjusted) & ~ARCHIVE:
                                raise _IniAttributesChanged("desktop.ini attributes changed during the write.")
                            set_handle_attrs(stream.fileno(), snapshot["attrs"], atime=snapshot.get("atime"),
                                             mtime=snapshot.get("mtime"))
                    except _IniAttributesChanged:
                        _write_ini_bytes(stream, expected)
                        raise
                    except OSError:
                        _write_ini_bytes(stream, expected)
                        set_handle_attrs(stream.fileno(), expected["attrs"], atime=expected.get("atime"),
                                         mtime=expected.get("mtime"))
                        raise
        except OSError:
            current = os.fstat(guard).st_file_attributes
            if current == (writable or 128):
                set_handle_attrs(guard, expected["attrs"])
            raise


class _IniAttributesChanged(OSError):
    pass


def _write_ini_bytes(stream, snapshot):
    stream.seek(0)
    stream.write(_content(snapshot))
    stream.truncate()
    stream.flush()
    os.fsync(stream.fileno())


def _write_json(path, data, *, expected):
    fd, name = tempfile.mkstemp(prefix=".carpet-color-", dir=path.parent)
    temp = Path(name)
    temporary_id = identity(os.fstat(fd))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        _check_snapshot(path, _snapshot(path), expected)
        if expected is None:
            rename_owned(temp, path, temporary_id)
        else:
            os.replace(temp, path)
    finally:
        _unlink_owned(temp, temporary_id)


def _attrs(path):
    return path.lstat().st_file_attributes


def _set_attrs(path, value, *, expected=None):
    info = path.lstat()
    with checked_handle(path, expected or identity(info), access=WRITE_ATTRIBUTES,
                        share=SHARE_READ | SHARE_WRITE, directory=stat.S_ISDIR(info.st_mode)) as descriptor:
        set_handle_attrs(descriptor, value)


def _set_folder_readonly(folder, expected, desired):
    with checked_handle(folder, access=WRITE_ATTRIBUTES, share=SHARE_READ | SHARE_WRITE,
                        directory=True) as descriptor:
        attrs = os.fstat(descriptor).st_file_attributes
        if bool(attrs & READONLY) != expected:
            raise OSError("The folder read-only flag changed outside Carpet Color.")
        set_handle_attrs(descriptor, (attrs & ~READONLY) | (READONLY if desired else 0))


def _invalidate_icon(path):
    """Only target a previously owned ICO. Never flush the shared folder icon."""
    shell = ctypes.windll.shell32
    try:
        lookup = shell.Shell_GetCachedImageIndexW
        update = shell.SHUpdateImageW
    except AttributeError:
        return
    lookup.argtypes = (wintypes.LPCWSTR, ctypes.c_int, wintypes.UINT)
    lookup.restype = ctypes.c_int
    update.argtypes = (*lookup.argtypes, ctypes.c_int)
    update.restype = None
    index = lookup(str(path), 0, 0)
    if index >= 0:
        update(str(path), 0, 0, index)
