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

from src.core.app_state import AppState
from src.core.icon_generator import FolderIconGenerator
from src.core.shell_customization import refresh_owned_icon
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
    changed: bool = False
    revision: str | None = None


class FolderManager:
    @staticmethod
    def apply_color(folder_path: str, hex_color: str, scale_percent: int = 100, *, emoji: str = "") -> FolderColorResult:
        def render(path):
            FolderIconGenerator.generate(hex_color, path, scale_percent=scale_percent, emoji=emoji)

        return FolderManager._change(folder_path, render, (hex_color, emoji))

    @staticmethod
    def restore_folder(folder_path: str) -> FolderColorResult:
        return FolderManager._change(folder_path, None)

    @staticmethod
    def undo_folder(folder_path: str, *, expected_revision=None) -> FolderColorResult:
        return FolderManager._change(folder_path, None, undo=True, expected_revision=expected_revision)

    @staticmethod
    def rename_folder(folder_path: str, name: str) -> FolderColorResult:
        try:
            folder = FolderManager._validate_folder(folder_path)
            if (not name or name in (".", "..") or name[-1] in (" ", ".")
                    or len(name.encode("utf-16-le")) > 510
                    or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                    or _is_reserved_name(name)):
                raise ValueError("Choose a name allowed by Windows.")
            target = folder.with_name(name)
            if target == folder and target.name == folder.name:
                return FolderColorResult(True, "Folder name unchanged.", folder)
            with _folder_lock(folder), ExitStack() as guards:
                for parent in reversed(folder.parents):
                    if parent != Path(parent.anchor):
                        guards.enter_context(checked_handle(parent, directory=True, share=SHARE_READ | SHARE_WRITE))
                before = identity(validate(folder.lstat(), folder, directory=True))
                if (folder / STATE_DIR).exists():
                    raise ValueError("Restore the legacy customization before renaming.")
                os.rename(folder, target)
                if identity(validate(target.lstat(), target, directory=True)) != before:
                    raise OSError("The folder identity changed.")
            _notify_explorer(target)
            return FolderColorResult(True, "Folder renamed.", target, changed=True)
        except (OSError, ValueError) as exc:
            return FolderColorResult(False, "Could not rename the folder.", error=str(exc))

    @staticmethod
    def folder_status(folder_path):
        try:
            folder = FolderManager._validate_folder(folder_path)
            journal = _journal_for(folder)
            if (folder / STATE_DIR).is_dir():
                return "Legacy customization", None
            if not (journal / "state.json").is_file():
                return "Original", None
            if (journal / "pending.json").exists():
                return "Needs review", None
            jid = identity(validate(journal.lstat(), journal, directory=True))
            state, _ = _load_state(journal / "state.json", jid)
            if state["active"]:
                if (not _same_snapshot(_snapshot(folder / INI), state["installed"])
                        or not _check_icon(folder, journal, state["active"])):
                    return "Changed outside the app", None
                return "Applied", state.get("appearance", [None])[0]
            return "Original", None
        except FileNotFoundError:
            return "Moved or removed", None
        except (OSError, ValueError):
            return "Unavailable", None

    @staticmethod
    def _change(folder_path, render, appearance=None, *, undo=False, expected_revision=None):
        restoring = render is None
        action = "restore the folder" if restoring else "apply the icon"
        try:
            folder = FolderManager._validate_folder(folder_path)
            with _folder_lock(folder), ExitStack() as guards:
                for element in (*reversed(folder.parents), folder):
                    if element != Path(element.anchor):
                        guards.enter_context(checked_handle(element, share=SHARE_READ | SHARE_WRITE, directory=True))
                icon_path, changed, revision = _change_folder(folder, render, appearance, undo, expected_revision)
            if changed:
                _notify_explorer(folder)
            message = "Folder restored." if restoring else "Color applied."
            if not changed:
                message = "This folder has no changes recorded by Carpet Color."
            return FolderColorResult(True, message, folder, icon_path, changed=changed, revision=revision)
        except (OSError, ValueError, RuntimeError) as exc:
            return FolderColorResult(False, f"Could not {action}.", error=str(exc))

    @staticmethod
    def _validate_folder(folder_path: str) -> Path:
        if not folder_path.strip():
            raise ValueError("Select a folder first.")
        target = Path(os.path.abspath(Path(folder_path).expanduser()))
        _reject_protected(target)
        for element in (*reversed(target.parents), target):
            if element != Path(element.anchor):
                validate(element.lstat(), element, directory=True)
        resolved = target.resolve(strict=True)
        _reject_protected(resolved)
        return resolved



def _is_reserved_name(name):
    check = getattr(os.path, "isreserved", None)
    return check(name) if check else Path(name).is_reserved()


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


def _journal_for(folder):
    volume, file_id = identity(validate(folder.lstat(), folder, directory=True))
    return AppState.default_state_path().parent / "folder-state" / f"{volume:x}-{file_id:x}"


def _ensure_storage(path):
    for component in (*reversed(path.parents), path):
        if component != Path(component.anchor):
            try:
                validate(component.lstat(), component, directory=True)
            except FileNotFoundError:
                component.mkdir(exist_ok=True)
                validate(component.lstat(), component, directory=True)


def _change_folder(folder, render, appearance=None, undo=False, expected_revision=None):
    old = folder / STATE_DIR
    legacy = old.exists() or old.is_symlink()
    if legacy and (render is not None or undo):
        raise ValueError("Restore the legacy customization before applying a new color.")
    journal = old if legacy else _journal_for(folder)
    created = False
    try:
        journal_id = identity(validate(journal.lstat(), journal, directory=True))
    except FileNotFoundError:
        if undo:
            raise ValueError('There is no change to undo for this folder.')
        if render is None:
            return None, False, None
        _ensure_storage(journal.parent)
        journal.mkdir()
        journal_id = identity(validate(journal.lstat(), journal, directory=True))
        created = True

    try:
        with ExitStack() as guards:
            if not legacy:
                for element in reversed(journal.parents):
                    if element != Path(element.anchor) and not folder.is_relative_to(element):
                        guards.enter_context(checked_handle(element, share=SHARE_READ | SHARE_WRITE, directory=True))
            guards.enter_context(checked_handle(journal, journal_id, share=SHARE_READ | SHARE_WRITE, directory=True))
            result, inactive = _change_managed(folder, journal, journal_id, render, created, legacy, appearance, undo, expected_revision)
    except (OSError, ValueError, RuntimeError):
        if created:
            _dispose_if_empty(journal, journal_id)
        raise
    if inactive:
        _dispose_if_empty(journal, journal_id)
    return result


def _change_managed(folder, journal, journal_id, render, created, legacy, appearance, undo, expected_revision):
    ini = folder / INI
    manifest = journal / "state.json"
    pending_path = journal / "pending.json"
    if created:
        previous = {"format": STATE_FORMAT, "journal": journal_id, "revision": "", "active": None,
                    "original": _snapshot(ini), "folder_attrs": _attrs(folder)}
        _write_json(manifest, previous, expected=None)
        manifest_snapshot = _snapshot(manifest)
    else:
        previous, manifest_snapshot = _load_state(manifest, journal_id)
        _recover(folder, journal, previous, pending_path)

    before = _snapshot(ini)
    initial_attrs = _attrs(folder)
    if undo:
        if expected_revision and previous["revision"] != expected_revision:
            raise ValueError("Folder changed or is unavailable.")
        if not previous.get("can_undo"):
            raise ValueError("There is no change to undo for this folder.")
        appearance = previous.get("undo")
        if appearance:
            color, emoji = appearance
            render = lambda path: FolderIconGenerator.generate(color, path, emoji=emoji)
    if not legacy and previous.get("revision") and not previous["active"]:
        _check_snapshot(ini, before, previous.get("original"))
    manual_removal = bool(previous["active"] and before is None and previous["original"] is None
                          and render is None and not undo)
    if previous["active"]:
        if not manual_removal:
            _check_snapshot(ini, before, previous["installed"])
        _check_icon(folder, journal, previous["active"])
    if render is None and not previous["active"]:
        return (None, False, None), True

    refresh_icon = False
    revision = uuid.uuid4().hex
    icon_path = folder / f"icon-{revision}.ico" if render is not None else None
    transfer = _transfer_path(folder, journal, revision)
    pending = {"format": STATE_FORMAT, "journal": journal_id, "revision": revision,
               "before": before, "folder_attrs": initial_attrs, "new_icon": None, "old_icon": previous["active"]}
    _write_json(pending_path, pending, expected=None)
    try:
        if render is None:
            desired = previous["original"]
            desired_attrs = (initial_attrs & ~READONLY) | (previous["folder_attrs"] & READONLY)
            mode = "edit" if desired is not None else ("missing" if manual_removal else "remove")
        else:
            with icon_path.open("xb"):
                pass
            icon_id = identity(validate(icon_path.lstat(), icon_path))
            pending["new_icon"] = {"name": icon_path.name, "id": icon_id, "local": True}
            _update_pending(pending_path, pending)
            with checked_handle(icon_path, icon_id, share=SHARE_READ | SHARE_WRITE):
                render(icon_path)
            _set_attrs(icon_path, _attrs(icon_path) | HIDDEN | SYSTEM, expected=icon_id)
            resource = f".\\{icon_path.name}"
            overlay = _overlay(before, resource + ",0")
            ordinary_folder = not initial_attrs & ~(stat.FILE_ATTRIBUTE_DIRECTORY | READONLY)
            refresh_icon = ordinary_folder and (previous["original"] is None or _is_unambiguous_overlay(overlay))
            if len(overlay) > MAX_INI_BYTES:
                raise OSError("The new desktop.ini would be too large to customize safely.")
            ini_attrs = (_flags(before) | HIDDEN | SYSTEM) & ~(READONLY | 128)
            desired = {"bytes": _encode(overlay), "attrs": ini_attrs}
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
        if refresh_icon:
            expected = dict(desired, id=before["id"]) if mode == "edit" else desired
            pending["shell_refresh"] = True
            _update_pending(pending_path, pending)
            with checked_handle(ini, expected["id"], share=SHARE_READ | SHARE_WRITE):
                _check_snapshot(ini, _snapshot(ini), expected)
                refresh_owned_icon(folder, resource)
                actual = _snapshot(ini)
                _check_snapshot(ini, actual, _native_snapshot(expected, actual))
                if actual["attrs"] != expected["attrs"]:
                    _set_attrs(ini, expected["attrs"], expected=expected["id"])
                if _attrs(folder) != desired_attrs:
                    raise OSError("Folder attributes changed during the operation. The current attributes were preserved.")
        current = dict(previous, revision=revision, active=pending["new_icon"], installed=_snapshot(ini),
                       retired=previous["active"], removed_ini=before["id"] if mode == "remove" else None,
                       appearance=appearance if render is not None else None,
                       undo=previous.get("appearance"), can_undo=not (undo or legacy or manual_removal))
        _write_json(manifest, current, expected=manifest_snapshot)
    except (OSError, ValueError, RuntimeError) as exc:
        try:
            _recover(folder, journal, previous, pending_path)
        except (OSError, ValueError) as rollback_error:
            raise OSError(f"{exc} Automatic recovery is pending: {rollback_error}") from exc
        raise

    try:
        _recover(folder, journal, current, pending_path)
    except OSError:
        pass  # Keep the committed journal for a later cleanup attempt.
    return (icon_path, True, revision if current["can_undo"] else None), not current["active"] and not current.get("can_undo")


def _transfer_path(folder, journal, revision):
    if journal == folder / STATE_DIR:
        return journal / f"ini-{revision}.tmp"
    return folder / f".carpet-color-{revision}.tmp"


def _icon_path(folder, journal, record):
    directory = folder if record.get("local") else journal
    return directory / record["name"]


def _check_icon(folder, journal, record):
    path = _icon_path(folder, journal, record)
    try:
        validate(path.lstat(), path, record["id"])
    except FileNotFoundError:
        return False
    return True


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
    transfer = _transfer_path(folder, journal, pending["revision"])
    if not committed and "after" in pending:
        current = _snapshot(ini)
        after = pending["after"]
        if not _same_snapshot(current, before):
            candidate = dict(after, id=before["id"]) if pending["mode"] == "edit" else after
            if pending.get("shell_refresh") and pending["mode"] in ("create", "edit"):
                candidate = _native_snapshot(candidate, current)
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
        _unlink_owned(transfer, before["id"])
    if pending.get("transfer"):
        _unlink_owned(transfer, pending["transfer"])
    stale = pending["old_icon"] if committed else pending["new_icon"]
    if stale:
        _unlink_owned(_icon_path(folder, journal, stale), stale["id"])
    _unlink_owned(pending_path, pending_snapshot["id"])


def _dispose_if_empty(journal, journal_id):
    manifest = journal / "state.json"
    try:
        with checked_handle(journal, journal_id, share=SHARE_READ | SHARE_WRITE, directory=True):
            entries = set(journal.iterdir())
            if entries == {manifest}:
                state, manifest_snapshot = _load_state(manifest, journal_id)
                if state["active"] or state.get("can_undo"):
                    return
                _unlink_owned(manifest, manifest_snapshot["id"])
            elif entries:
                return
        _unlink_owned(journal, journal_id, directory=True)
    except (OSError, ValueError):
        # Preserve a collision or any files left for recovery.
        return


def _valid_id(value):
    return isinstance(value, list) and len(value) == 2 and all(type(item) is int and item >= 0 for item in value) and value[1] > 0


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
            if value is not None and (not ICON_NAME.fullmatch(value["name"]) or not _valid_id(value["id"])
                                      or type(value.get("local", False)) is not bool):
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
        if type(state["folder_attrs"]) is not int:
            raise ValueError
        if pending and "shell_refresh" in state and (state["shell_refresh"] is not True or not state["new_icon"]):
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


def _native_snapshot(expected, actual):
    # The Shell can clear Archive while rewriting the same IconResource value.
    if actual is not None and actual["attrs"] == expected["attrs"] & ~ARCHIVE:
        return dict(expected, attrs=actual["attrs"])
    return expected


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


def _is_unambiguous_overlay(overlay):
    """Limit native writes to installed INIs with one unambiguous icon key."""
    section = None
    sections = set()
    keys = set()
    icon = (".shellclassinfo", "iconresource")
    for line in overlay.decode("utf-16").splitlines():
        line = line.strip()
        if not line or line.startswith(";"):
            continue
        if any(ord(char) < 32 for char in line):
            return False
        if re.fullmatch(r"\[[.a-zA-Z0-9_]+\]", line):
            section = line[1:-1].casefold()
            if section in sections:
                return False
            sections.add(section)
            continue
        key, separator, _ = line.partition("=")
        entry = (section, key.strip().casefold())
        if section is None or not separator or not re.fullmatch(r"[a-zA-Z0-9_]+", key.strip()) or entry in keys:
            return False
        keys.add(entry)
    return icon in keys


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


def _notify_explorer(folder):
    notify = ctypes.windll.shell32.SHChangeNotify
    notify.argtypes = (wintypes.LONG, wintypes.UINT, wintypes.LPCWSTR, wintypes.LPCWSTR)
    notify.restype = None
    notify(0x00000800, 0x2005, str(folder), None)  # SHCNE_ATTRIBUTES
    notify(0x00002000, 0x2005, str(folder), None)  # SHCNE_UPDATEITEM
    notify(0x00001000, 0x2005, str(folder.parent), None)  # SHCNE_UPDATEDIR
