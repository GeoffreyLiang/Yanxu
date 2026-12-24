"""Windows AppContainer per run + kill-on-close Job. No unisolated fallback."""

import contextlib
import ctypes as ct
from ctypes import wintypes as wt
import hashlib
import msvcrt
import os
from pathlib import Path
import subprocess
import time

import win32api
import win32con
import win32job
import win32security as sec
import win32process
import win32event

K = ct.WinDLL("kernel32", use_last_error=True)
U = ct.WinDLL("userenv", use_last_error=True)
A = ct.WinDLL("advapi32", use_last_error=True)
P = ct.c_void_p
SZ = ct.c_size_t
U.DeriveAppContainerSidFromAppContainerName.argtypes = [wt.LPCWSTR, ct.POINTER(P)]
U.CreateAppContainerProfile.argtypes = [
    wt.LPCWSTR,
    wt.LPCWSTR,
    wt.LPCWSTR,
    P,
    wt.DWORD,
    ct.POINTER(P),
]
U.DeleteAppContainerProfile.argtypes = [wt.LPCWSTR]
A.FreeSid.argtypes = [P]
A.FreeSid.restype = P
A.ConvertSidToStringSidW.argtypes = [P, ct.POINTER(wt.LPWSTR)]
K.LocalFree.argtypes = [P]
K.LocalFree.restype = P
K.InitializeProcThreadAttributeList.argtypes = [P, wt.DWORD, wt.DWORD, ct.POINTER(SZ)]
K.UpdateProcThreadAttribute.argtypes = [P, wt.DWORD, SZ, P, SZ, P, P]
K.DeleteProcThreadAttributeList.argtypes = [P]
K.CreateProcessW.argtypes = [
    wt.LPCWSTR,
    wt.LPWSTR,
    P,
    P,
    wt.BOOL,
    wt.DWORD,
    P,
    wt.LPCWSTR,
    P,
    P,
]
K.CloseHandle.argtypes = [wt.HANDLE]
K.ResumeThread.argtypes = [wt.HANDLE]
K.ResumeThread.restype = wt.DWORD


class SecurityCaps(ct.Structure):
    _fields_ = [("sid", P), ("caps", P), ("count", wt.DWORD), ("reserved", wt.DWORD)]


class StartupInfo(ct.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("reserved", P),
        ("desktop", P),
        ("title", P),
        ("coords", wt.DWORD * 7),
        ("flags", wt.DWORD),
        ("show", wt.WORD),
        ("r", wt.WORD),
        ("res", P),
        ("stdin", wt.HANDLE),
        ("stdout", wt.HANDLE),
        ("stderr", wt.HANDLE),
        ("attrs", P),
    ]


class ProcessInfo(ct.Structure):
    _fields_ = [
        ("process", wt.HANDLE),
        ("thread", wt.HANDLE),
        ("pid", wt.DWORD),
        ("tid", wt.DWORD),
    ]


@contextlib.contextmanager
def container_sid(name):
    p = P()
    if U.DeriveAppContainerSidFromAppContainerName(name, ct.byref(p)) != 0:
        raise OSError("无法派生隔离身份")
    try:
        out = wt.LPWSTR()
        if not A.ConvertSidToStringSidW(p, ct.byref(out)):
            raise ct.WinError(ct.get_last_error())
        try:
            yield p, out.value
        finally:
            K.LocalFree(out)
    finally:
        A.FreeSid(p)


def identity(path):
    return "Yanxu.Run." + hashlib.sha256(str(path).casefold().encode()).hexdigest()[:32]


@contextlib.contextmanager
def card_lock(path, cohort):
    """First byte serializes admission. Second byte stays locked for the whole run."""
    import pywintypes
    import win32file

    with open(path, "a+b", buffering=0) as stream:
        f = msvcrt.get_osfhandle(stream.fileno())

        def lock(n, flags):
            offset = pywintypes.OVERLAPPED()
            offset.Offset = n
            win32file.LockFileEx(f, flags, 1, 0, offset)
            return offset

        gate = lock(0, 2)
        try:
            try:
                exclusive = lock(1, 3)
            except pywintypes.error as ex:
                if ex.winerror != 33 or not cohort:
                    raise BlockingIOError("显卡正在使用") from ex
                try:
                    lock(1, 1)
                except pywintypes.error as conflict:
                    raise BlockingIOError("独占任务尚未释放") from conflict
                stream.seek(2)
                if stream.read(256) != cohort.encode("ascii"):
                    raise BlockingIOError("另一个工作区正在使用显卡")
            else:
                if cohort:
                    stream.truncate(2)
                    stream.seek(2)
                    stream.write(cohort.encode("ascii"))
                    win32file.UnlockFileEx(f, 1, 0, exclusive)
                    lock(1, 1)
        finally:
            win32file.UnlockFileEx(f, 1, 0, gate)
        yield


def grant(path, sid, *, write=False):
    """Only called on the broker's own staging objects. Never alter an original file."""
    path = Path(path)
    if path.is_symlink() or path.is_junction() or not path.exists():
        raise ValueError("拒绝隔离目录外链")
    obj = sec.SE_FILE_OBJECT
    flags = sec.DACL_SECURITY_INFORMATION
    sd = sec.GetNamedSecurityInfo(str(path), obj, flags)
    acl = sd.GetSecurityDescriptorDacl()
    if acl is None:
        raise PermissionError("缺少 NTFS 权限表")
    trustee = sec.ConvertStringSidToSid(sid)
    mask = 0x1301BF if write else 0x1200A9
    inherit = 3 if path.is_dir() else 0
    for i in range(acl.GetAceCount()):
        hdr, rights, owner = acl.GetAce(i)
        if (
            hdr[0] == 0
            and owner == trustee
            and (rights & mask) == mask
            and (hdr[1] & inherit) == inherit
        ):
            return
    acl.AddAccessAllowedAceEx(sec.ACL_REVISION, inherit, mask, trustee)
    sec.SetNamedSecurityInfo(str(path), obj, flags, None, None, acl, None)


def private_root(path):
    """A private tree writable only by the service account and LocalSystem."""
    path = Path(path)
    if path.is_symlink() or path.is_junction():
        raise PermissionError("不使用重解析目录")
    user = sec.GetTokenInformation(
        sec.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY),
        sec.TokenUser,
    )[0]
    acl = sec.ACL()
    for sid in (user, sec.ConvertStringSidToSid("S-1-5-18")):
        acl.AddAccessAllowedAceEx(sec.ACL_REVISION, 3, 0x1F01FF, sid)
    sec.SetNamedSecurityInfo(
        str(path),
        sec.SE_FILE_OBJECT,
        sec.DACL_SECURITY_INFORMATION | sec.PROTECTED_DACL_SECURITY_INFORMATION,
        None,
        None,
        acl,
        None,
    )


def prepare_runtime(path):
    if (
        not (path / "yanxu-runtime.json").is_file()
        or not (path / "python.exe").is_file()
    ):
        raise ValueError("未找到研序独立科研环境")
    # Shared libraries contain no task data. No write access for any package.
    grant(path, "S-1-15-2-1")


def runtime_env(runtime, temp, cuda):
    win = Path(os.environ["SystemRoot"])
    return dict(
        SystemRoot=str(win),
        WINDIR=str(win),
        COMSPEC=str(win / "System32" / "cmd.exe"),
        PATH=os.pathsep.join(
            map(str, (runtime, runtime / "Library/bin", win / "System32", win))
        ),
        HOME=str(temp),
        USERPROFILE=str(temp),
        TEMP=str(temp),
        TMP=str(temp),
        APPDATA=str(temp),
        LOCALAPPDATA=str(temp),
        MPLCONFIGDIR=str(temp / "mpl"),
        NUMBER_OF_PROCESSORS=str(os.cpu_count()),
        PROCESSOR_ARCHITECTURE="AMD64",
        PYTHONUTF8="1",
        CUDA_VISIBLE_DEVICES="0" if cuda else "",
        CUDA_CACHE_DISABLE="1",
        OPEN3D_CPU_RENDERING="true",
        PYTHONDONTWRITEBYTECODE="1",
    )


class Container:
    def __init__(self, name, argv, cwd, env, out, err):
        self.job = win32job.CreateJobObject(None, "Yanxu.J." + os.urandom(16).hex())
        self.name = name
        sid0 = P()
        code = U.CreateAppContainerProfile(name, name, name, None, 0, ct.byref(sid0))
        if code != 0:
            raise OSError("隔离配置创建失败 %08x" % (code & 0xFFFFFFFF))
        A.FreeSid(sid0)
        typ = win32job.JobObjectExtendedLimitInformation
        limits = win32job.QueryInformationJobObject(self.job, typ)
        limits["BasicLimitInformation"]["LimitFlags"] |= (
            win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        )
        win32job.SetInformationJobObject(self.job, typ, limits)
        pi = ProcessInfo()
        size = SZ()
        K.InitializeProcThreadAttributeList(None, 3, 0, ct.byref(size))
        table = ct.create_string_buffer(size.value)
        if not K.InitializeProcThreadAttributeList(table, 3, 0, ct.byref(size)):
            raise ct.WinError(ct.get_last_error())

        def attr(key, data):
            if not K.UpdateProcThreadAttribute(
                table, 0, key, ct.byref(data), ct.sizeof(data), None, None
            ):
                raise ct.WinError(ct.get_last_error())

        try:
            with container_sid(name) as (sid, _), open(os.devnull, "rb") as inp:
                caps = SecurityCaps(sid, None, 0, 0)
                attr(0x20009, caps)
                jobs = (wt.HANDLE * 1)(int(self.job))
                attr(0x2000D, jobs)
                handles = (wt.HANDLE * 3)(
                    *[msvcrt.get_osfhandle(f.fileno()) for f in (inp, out, err)]
                )
                attr(0x20002, handles)
                si = StartupInfo()
                si.cb = ct.sizeof(si)
                si.flags = 0x101
                si.stdin, si.stdout, si.stderr = handles
                si.attrs = ct.addressof(table)
                cmd = ct.create_unicode_buffer(
                    subprocess.list2cmdline([str(x) for x in argv])
                )
                envbuf = ct.create_unicode_buffer(
                    "\0".join(k + "=" + str(env[k]) for k in sorted(env, key=str.upper))
                    + "\0"
                )
                try:
                    for f in handles:
                        os.set_handle_inheritable(f, True)
                    if not K.CreateProcessW(
                        str(argv[0]),
                        cmd,
                        None,
                        None,
                        True,
                        0x08000000 | 0x80000 | 0x400,
                        envbuf,
                        str(cwd),
                        ct.byref(si),
                        ct.byref(pi),
                    ):
                        raise ct.WinError(ct.get_last_error())
                finally:
                    for f in handles:
                        os.set_handle_inheritable(f, False)
            self.pid = pi.pid
            self.process = win32api.OpenProcess(
                win32con.SYNCHRONIZE | 0x1000, False, pi.pid
            )
        except BaseException:
            self.job.Close()
            U.DeleteAppContainerProfile(name)
            raise
        finally:
            if pi.process:
                K.CloseHandle(pi.process)
            if pi.thread:
                K.CloseHandle(pi.thread)
            K.DeleteProcThreadAttributeList(table)

    def poll(self):
        if win32event.WaitForSingleObject(self.process, 0) == win32event.WAIT_TIMEOUT:
            return None
        return win32process.GetExitCodeProcess(self.process)

    def accounting(self):
        return win32job.QueryInformationJobObject(
            self.job, win32job.JobObjectBasicAccountingInformation
        )

    def peak_kib(self):
        return (
            win32job.QueryInformationJobObject(
                self.job, win32job.JobObjectExtendedLimitInformation
            )["PeakJobMemoryUsed"]
            // 1024
        )

    def suspend(self, paused):
        import psutil

        parent = psutil.Process(self.pid)
        for p in [parent, *parent.children(recursive=True)]:
            with contextlib.suppress(psutil.NoSuchProcess):
                (p.suspend if paused else p.resume)()

    def stop(self):
        win32job.TerminateJobObject(self.job, 1)

    def close(self):
        try:
            self.stop()
            deadline = time.monotonic() + 6
            while self.accounting()["ActiveProcesses"]:
                if time.monotonic() >= deadline:
                    raise TimeoutError("未能核实进程树释放")
                time.sleep(0.01)
        finally:
            self.job.Close()
            self.process.Close()
            U.DeleteAppContainerProfile(self.name)
