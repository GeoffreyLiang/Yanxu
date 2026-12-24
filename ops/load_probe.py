"""Read-only Windows host CPU and physical memory counters for WSL."""

import ctypes as ct
import json
import os
import shutil
import sys
from pathlib import Path


def backing_drive(distro):
    """Find the volume containing the active distro's VHD, including moved distros."""
    import winreg

    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Lxss"
    ) as root:
        for index in range(winreg.QueryInfoKey(root)[0]):
            with winreg.OpenKey(root, winreg.EnumKey(root, index)) as key:
                if (
                    winreg.QueryValueEx(key, "DistributionName")[0].casefold()
                    != distro.casefold()
                ):
                    continue
                base = Path(os.path.expandvars(winreg.QueryValueEx(key, "BasePath")[0]))
                try:
                    name = winreg.QueryValueEx(key, "VhdFileName")[0]
                except FileNotFoundError:
                    name = "ext4.vhdx"
                return (base / name).resolve(strict=True)
    raise OSError("WSL distribution not registered")


def sample(distro):
    metrics = [ct.c_uint64() for _ in range(3)]
    kernel = ct.windll.kernel32
    if not kernel.GetSystemTimes(*(ct.byref(x) for x in metrics)):
        raise OSError("GetSystemTimes")
    idle, system, user = (x.value for x in metrics)
    mem = (ct.c_uint64 * 8)()
    mem[0] = ct.sizeof(mem)
    if not kernel.GlobalMemoryStatusEx(ct.byref(mem)):
        raise OSError("GlobalMemoryStatusEx")
    if distro is None:
        return dict(total=system+user,idle=idle,cpus=os.cpu_count(),memory=mem[1],available=mem[2])
    vhd = backing_drive(distro)
    return dict(
        total=system + user,
        idle=idle,
        cpus=os.cpu_count(),
        memory=mem[1],
        available=mem[2],
        disk_drive=vhd.drive,
        disk_free=shutil.disk_usage(vhd.parent).free,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            sample(
                sys.argv[1]
                if len(sys.argv) > 1
                else os.environ.get("WSL_DISTRO_NAME", "Ubuntu")
            )
        )
    )
