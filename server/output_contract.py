"""模型和研序共同识别的评价文件。目录以外的文件一律不参与登记。"""

import hashlib
import os
import re
import stat
from pathlib import PurePosixPath

from .safety import relative_file, secret_rx

# 不以“非权重”作为筛选条件。通用数组、压缩包、日志、配置等均不在此列。
FORMATS = frozenset(
    "ply pcd obj glb stl off xyz xyzrgb las laz png jpg jpeg webp bmp tif tiff exr pfm "
    "pgm ppm gif mp4 webm".split()
)
MAX_FILES = 100000
MAX_RECEIPT = 64 << 20
PROTECTED = re.compile(
    r"(?:^|[._ -])(?:weights?|checkpoints?|ckpt|models?|logs?|metrics?|configs?|"
    r"datasets?|inputs?|originals?|ground[_ -]?truth|gt|labels?|train|training|"
    r"pt|pth|safetensors|onnx|pkl|bin|h5|npz|npy)(?:$|[._ -])",
    re.I,
)


def evaluation_file(name):
    if not isinstance(name, str) or not name:
        return False
    path = PurePosixPath(name)
    return (
        path.suffix[1:].lower() in FORMATS
        and not re.search(
            r"权重|检查点|训练日志|原始数据|原始点云|原图|标注|真值|训练曲线|评价指标", name
        )
        and not secret_rx.search(name)
        and not re.search(r'[<>"|?*\u202a-\u202e\u2066-\u2069]', name)
        and all(not s.startswith(".") and not PROTECTED.search(s) for s in path.parts)
        and relative_file(name) == name
    )


def identity(info):
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size <= 0:
        raise ValueError("评价结果必须是非空、无硬链接的普通文件")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def measure(stream):
    before = identity(os.fstat(stream.fileno()))
    h = hashlib.sha256()
    header = stream.read(65536)
    if header.startswith(b"ply") and all(
        flag in header.split(b"end_header", 1)[0]
        for flag in (b"f_dc_0", b"opacity", b"scale_0", b"rot_0")
    ):
        raise ValueError("检测到可能保存高斯模型参数的 PLY，停止登记")
    h.update(header)
    for block in iter(lambda: stream.read(1 << 20), b""):
        h.update(block)
    if identity(os.fstat(stream.fileno())) != before:
        raise ValueError("结果在读取时发生变化")
    return {"bytes": before[2], "sha256": h.hexdigest()}
