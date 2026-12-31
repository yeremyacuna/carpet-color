"""Windows file operations that validate identity on the handle they mutate."""

from __future__ import annotations

import ctypes
import os
import stat
from contextlib import contextmanager
from ctypes import wintypes
from functools import lru_cache


READONLY, HIDDEN, SYSTEM, ARCHIVE = 1, 2, 4, 32
SETTABLE = READONLY | HIDDEN | SYSTEM | ARCHIVE | 128 | 256 | 4096 | 8192
READ_ATTRIBUTES, WRITE_ATTRIBUTES = 0x80, 0x100
DELETE = 0x10000
GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
SHARE_READ, SHARE_WRITE = 1, 2


class BasicInfo(ctypes.Structure):
    _fields_ = [("creation", ctypes.c_longlong), ("access", ctypes.c_longlong),
                ("write", ctypes.c_longlong), ("change", ctypes.c_longlong), ("attrs", wintypes.DWORD)]


class RenameInfo(ctypes.Structure):
    _fields_ = [("flags", wintypes.DWORD), ("root", wintypes.HANDLE),
                ("length", wintypes.DWORD), ("name", wintypes.WCHAR)]


@lru_cache(maxsize=1)
def _kernel():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                   wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.SetFileInformationByHandle.argtypes = (wintypes.HANDLE, ctypes.c_int,
                                                   wintypes.LPVOID, wintypes.DWORD)
    kernel.SetFileInformationByHandle.restype = wintypes.BOOL
    return kernel


def identity(info):
    return [info.st_dev, info.st_ino]


def validate(info, path, expected=None, *, directory=False):
    is_type = stat.S_ISDIR if directory else stat.S_ISREG
    if (not is_type(info.st_mode) or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not info.st_ino or (not directory and info.st_nlink != 1)):
        raise OSError(f"{path.name} must be a regular {'directory' if directory else 'file'} without links.")
    if expected is not None and identity(info) != expected:
        raise OSError(f"{path.name} was replaced outside Carpet Color. The current item was preserved.")
    return info


@contextmanager
def checked_handle(path, expected=None, *, access=READ_ATTRIBUTES, share=SHARE_READ, directory=False):
    import msvcrt

    kernel = _kernel()
    # OPEN_REPARSE_POINT opens the link itself. BACKUP_SEMANTICS permits directory handles.
    handle = kernel.CreateFileW(str(path), access, share, None, 3, 0x02200000, None)
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        if error in (2, 3):
            raise FileNotFoundError(str(path))
        raise ctypes.WinError(error)
    try:
        descriptor = msvcrt.open_osfhandle(handle, os.O_BINARY | (os.O_RDWR if access & GENERIC_WRITE else 0))
    except OSError:
        kernel.CloseHandle(handle)
        raise
    try:
        validate(os.fstat(descriptor), path, expected, directory=directory)
        yield descriptor
    finally:
        os.close(descriptor)


def _set_info(descriptor, information_class, data):
    import msvcrt

    if not _kernel().SetFileInformationByHandle(msvcrt.get_osfhandle(descriptor), information_class,
                                                 ctypes.byref(data), ctypes.sizeof(data)):
        raise ctypes.WinError(ctypes.get_last_error())


def set_handle_attrs(descriptor, attrs, *, atime=None, mtime=None):
    previous = os.fstat(descriptor).st_file_attributes
    attrs = attrs & SETTABLE & ~128
    if atime is None and mtime is None and (previous & SETTABLE & ~128) == attrs:
        return
    # FILETIME counts 100-ns intervals since 1601. Zero leaves the timestamps unchanged.
    to_filetime = lambda value: 0 if value is None else value // 100 + 116444736000000000
    _set_info(descriptor, 0, BasicInfo(0, to_filetime(atime), to_filetime(mtime), 0, attrs or 128))


def unlink_owned(path, expected, *, directory=False):
    """Delete only the recorded, single-link object. Its attributes are never changed."""
    if expected is None:
        raise OSError(f"Carpet Color has no ownership record for {path.name}.")
    try:
        with checked_handle(path, expected, access=DELETE | READ_ATTRIBUTES, directory=directory) as descriptor:
            _set_info(descriptor, 21, wintypes.DWORD(0x11))
    except FileNotFoundError:
        return


def rename_owned(source, destination, expected, *, directory=False):
    """Rename the checked object without replacing anything at the destination."""
    with checked_handle(source, expected, access=DELETE | READ_ATTRIBUTES, directory=directory) as descriptor:
        encoded = str(destination).encode("utf-16-le")
        buffer = ctypes.create_string_buffer(RenameInfo.name.offset + len(encoded) + ctypes.sizeof(wintypes.WCHAR))
        info = RenameInfo.from_buffer(buffer)
        info.length = len(encoded)
        ctypes.memmove(ctypes.addressof(buffer) + RenameInfo.name.offset, encoded, len(encoded))
        _set_info(descriptor, 3, buffer)
