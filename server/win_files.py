"""NTFS path pins for read-only manifests and confirmed version retirement."""

import contextlib
import msvcrt
import os
import stat
from pathlib import Path

import win32con
import win32file
import pywintypes

from .rules import require


def local(path):
    path = Path(path)
    require(
        path.is_absolute()
        and len(path.drive) == 2
        and path.drive.endswith(":")
        and win32file.GetDriveType(path.anchor) == win32file.DRIVE_FIXED,
        "仅支持本机固定盘文件",
        "SCOPE_DENIED",
    )
    return path


def piece(name):
    require(
        name not in ("", ".", "..")
        and not any(t in name for t in ":/\\")
        and not os.path.isreserved(name),
        "无效 Windows 文件名",
        "SCOPE_DENIED",
    )
    return name


def regular(path, *, folder=False, allow_change=False):
    """OPEN_REPARSE_POINT prevents following a leaf link. Pin parents separately."""
    path = local(path)
    flags = 0x00200000 | (0x02000000 if folder else 0)
    try:
        handle = win32file.CreateFile(
            str(path),
            0x80 if folder else win32con.GENERIC_READ,
            win32con.FILE_SHARE_READ
            | (win32con.FILE_SHARE_WRITE if folder or allow_change else 0),
            None,
            win32con.OPEN_EXISTING,
            flags,
            None,
        )
    except pywintypes.error as exc:
        if exc.winerror in (2, 3):
            raise FileNotFoundError(str(path)) from exc
        raise OSError(exc.winerror, "读取失败或文件被占用") from exc
    try:
        info = win32file.GetFileInformationByHandle(handle)
        require(
            not info[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and bool(info[0] & stat.FILE_ATTRIBUTE_DIRECTORY) == folder
            and (folder or info[7] == 1),
            "禁止链接、重解析点或特殊文件",
            "SCOPE_DENIED",
        )
        if folder:
            return handle
        return msvcrt.open_osfhandle(handle.Detach(), os.O_RDONLY | os.O_BINARY)
    except BaseException:
        handle.Close()
        raise


@contextlib.contextmanager
def directory(root, *parts):
    root = local(root)
    with contextlib.ExitStack() as stack:
        for name in parts:
            root = root / piece(name)
            handle = regular(root, folder=True)
            stack.callback(handle.Close)
        yield root


@contextlib.contextmanager
def opened(parent, name, device=None, directory=False):
    path = Path(parent) / piece(name) if parent else local(name)
    st = path.lstat()
    require(
        not st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        and (device is None or st.st_dev == device),
        "拒绝重解析路径或跨卷访问",
        "SCOPE_DENIED",
    )
    if stat.S_ISDIR(st.st_mode):
        handle = regular(path, folder=True)
        try:
            yield path, path.stat()
        finally:
            handle.Close()
    else:
        require(not directory and stat.S_ISREG(st.st_mode), "只能读取普通文件")
        fd = regular(path)
        try:
            yield fd, os.fstat(fd)
        finally:
            os.close(fd)


def info(parent, name):
    result = (parent / piece(name)).lstat()
    require(
        not result.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
        "禁止重解析路径",
        "SCOPE_DENIED",
    )
    return result
